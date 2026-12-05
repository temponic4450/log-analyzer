# 2026-12-05 13:17:32 +0900
# TODO 뼈대를 채운 뒤 설명 주석으로 정리했다. 중복 처리 B(offset 컬럼 + UNIQUE) 반영.
"""9주차 3단계: Kafka 토픽 access-logs 를 읽어 LogParser 로 파싱하고 etl/logs.db 에 적재하는 consumer.

실행: cd etl && ../.venv/bin/python consumer.py   (먼저 producer.py 로 메시지를 넣어 둔다)

방식: "배치형 consumer"
  토픽에 쌓인 메시지를 끝까지 읽고(일정 시간 새 메시지가 없으면 멈춤) → 한 번에 파싱·적재 → offset 커밋.
  offset 은 자동 커밋을 끄고, DB 적재가 성공한 "뒤에" 직접 커밋한다 (at-least-once).
  순서를 바꿔 커밋을 먼저 하면, 커밋 후 적재 전에 죽었을 때 그 메시지는 다시 읽히지 않아 데이터가 사라진다.

중복 처리 (at-least-once + 멱등 sink)
  at-least-once 라서 "적재 후 커밋 전에 죽음", "offset 리셋" 이 일어나면 같은 메시지를 다시 읽는다.
  메시지 하나는 (topic, partition, offset) 으로 유일하므로, 이 3개를 행과 같이 저장하고 UNIQUE 로 묶은 뒤
  INSERT OR IGNORE 로 넣으면 다시 읽어도 DB 에는 한 번만 남는다.
  단, producer 를 다시 돌려 같은 파일을 또 보내면 Kafka 입장에선 "새 offset 의 새 메시지"라 이걸로는 못 막는다 (producer 쪽 과제).

확인 절차:
  1) 한 번 실행            → inserted 가 토픽 메시지 수만큼
  2) 그냥 다시 실행        → consumed=0 (offset 커밋이 됐으니까)
  3) offset 을 맨 앞으로 되돌리고 다시 실행 → consumed>0, inserted=0, duplicates=consumed  ← 중복 방지 확인
     docker exec ai_log_analyzer_kafka /opt/kafka/bin/kafka-consumer-groups.sh \
       --bootstrap-server localhost:9092 --group log-etl --topic access-logs --reset-offsets --to-earliest --execute
     (리셋은 그룹에 붙은 consumer 가 없을 때만 된다. consumer 가 끝난 뒤에 실행)
"""
import logging
import os
import sqlite3
import sys
from pathlib import Path

from confluent_kafka import Consumer, KafkaError

# 2026-12-05 12:56:48 +0900
# 메시지마다 offset 을 붙여야 해서 parse_lines(목록) 대신 parse_line(한 줄)을 직접 쓴다.
from parser import LogParser

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

# 2026-12-04 23:43:08 +0900
# 설정값. group.id 가 같으면 Kafka 가 "이 그룹이 어디까지 읽었는지(offset)"를 기억한다.
HERE = Path(__file__).resolve().parent
DB_PATH = HERE / "logs.db"
TOPIC = "access-logs"
BOOTSTRAP = os.getenv("KAFKA_BOOTSTRAP", "localhost:9092")
GROUP_ID = os.getenv("KAFKA_GROUP_ID", "log-etl")
IDLE_POLLS = 5          # poll(1.0) 이 연속으로 이만큼 비면 "다 읽었다"고 보고 멈춘다 (약 5초)


# 2026-12-04 23:43:08 +0900
# 적재 전후 건수를 비교하기 위한 헬퍼. 테이블이 아직 없으면 0.
def count_rows(db_path: Path) -> int:
    if not db_path.exists():
        return 0
    with sqlite3.connect(db_path) as conn:
        try:
            return conn.execute("SELECT count(*) FROM logs").fetchone()[0]
        except sqlite3.OperationalError:
            return 0


# 2026-12-05 12:56:48 +0900
# Kafka 메시지 식별자를 저장할 컬럼.
# 이름에 kafka_ 를 붙이는 이유: OFFSET 은 SQL 예약어라 그대로 쓰면 매번 따옴표로 감싸야 한다.
LOG_COLUMNS = ["ip", "ident", "user", "time", "method", "path", "protocol", "status", "size"]
KAFKA_COLUMNS = ["kafka_topic", "kafka_partition", "kafka_offset"]
# 2026-12-05 13:17:32 +0900
# ALTER TABLE 로 컬럼을 붙일 때 쓸 타입.
KAFKA_COLUMN_TYPES = {"kafka_topic": "TEXT", "kafka_partition": "INTEGER", "kafka_offset": "INTEGER"}


# 2026-12-05 12:56:48 +0900
# logs 테이블·kafka_* 컬럼·UNIQUE 인덱스가 "있게" 만든다. 몇 번을 불러도 결과가 같아야 한다(멱등).
def ensure_table(conn: sqlite3.Connection) -> None:
    # 2026-12-05 13:17:32 +0900
    # 1) 테이블이 없으면 만든다. 타입은 run.py(to_sql)가 만드는 logs 와 맞춘다.
    #    UNIQUE 는 여기 넣지 않고 3)에서 인덱스로 따로 만든다 (run.py 의 replace 가 테이블을 새로 만들면 여기 적은 제약은 사라지기 때문).
    conn.execute("""
        CREATE TABLE IF NOT EXISTS logs (
            ip TEXT,
            ident TEXT,
            "user" TEXT,
            time TEXT,
            method TEXT,
            path TEXT,
            protocol TEXT,
            status INTEGER,
            size REAL,
            kafka_topic TEXT,
            kafka_partition INTEGER,
            kafka_offset INTEGER
        )
    """)

    # 2) run.py 가 to_sql(replace) 로 만든 logs 에는 kafka_* 컬럼이 없다. 없는 것만 추가한다.
    #    run.py 가 넣은 행은 kafka_* 가 NULL. SQLite UNIQUE 는 NULL 끼리 충돌로 보지 않아서 그대로 공존한다.
    existing_columns = {row[1] for row in conn.execute("PRAGMA table_info(logs)")}
    for col in KAFKA_COLUMNS:
        if col not in existing_columns:
            conn.execute(f"ALTER TABLE logs ADD COLUMN {col} {KAFKA_COLUMN_TYPES[col]}")

    # 3) 중복 방지의 핵심. 같은 (topic, partition, offset) 은 한 번만 들어가게 한다.
    conn.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS ux_logs_kafka "
        "ON logs(kafka_topic, kafka_partition, kafka_offset)"
    )


# 2026-12-05 12:56:48 +0900
# rows(dict 목록)를 INSERT OR IGNORE 로 넣고, "실제로 들어간" 행 수를 반환한다.
# UNIQUE 에 걸려 무시된 행은 rowcount 에 잡히지 않는다. commit 은 호출하는 쪽의 with 블록이 끝날 때 된다.
def insert_rows(conn: sqlite3.Connection, rows: list[dict]) -> int:
    cols = LOG_COLUMNS + KAFKA_COLUMNS
    sql = f"INSERT OR IGNORE INTO logs ({', '.join(cols)}) VALUES ({', '.join('?' * len(cols))})"
    cur = conn.executemany(sql, [tuple(r[c] for c in cols) for r in rows])
    return cur.rowcount


# 2026-12-05 13:17:32 +0900
# 메시지 하나를 파싱해서 kafka_* 값을 붙인 dict 로 만든다. 파싱 실패 줄은 경고 후 건너뛴다.
# parse_lines(lines) 를 쓰지 않는 이유: 실패한 줄이 빠지면 결과와 offset 의 짝이 어긋난다.
def to_rows(records: list[tuple[str, str, int, int]]) -> list[dict]:
    parser = LogParser()
    rows: list[dict] = []
    for line, topic, partition, offset in records:
        try:
            entry = parser.parse_line(line)
        except ValueError as e:
            logger.warning("offset %d skipped: %s", offset, e)
            continue
        rows.append({**entry, "kafka_topic": topic, "kafka_partition": partition, "kafka_offset": offset})
    return rows


# 2026-12-04 23:43:08 +0900
# 메인 흐름: 구독 → poll 로 메시지 모으기 → 파싱·적재 → offset 커밋 → 검증.
def main() -> int:
    # 적재 성공 후 직접 커밋하려고 자동 커밋을 끈다. earliest: 이 그룹이 처음이면 맨 앞부터 읽는다.
    consumer = Consumer({
        "bootstrap.servers": BOOTSTRAP,
        "group.id": GROUP_ID,
        "auto.offset.reset": "earliest",
        "enable.auto.commit": False,
    })
    consumer.subscribe([TOPIC])

    # 2026-12-05 13:17:32 +0900
    # 줄과 메시지 식별자를 같이 모은다: (줄, topic, partition, offset)
    records: list[tuple[str, str, int, int]] = []
    idle = 0
    try:
        while idle < IDLE_POLLS:
            msg = consumer.poll(1.0)        # 메시지 1개, 최대 1초 대기
            if msg is None:
                idle += 1
                continue
            idle = 0

            # 파티션 끝 도달 같은 정보성 이벤트는 KafkaError._PARTITION_EOF 코드로 온다.
            if msg.error():
                if msg.error().code() == KafkaError._PARTITION_EOF:
                    logger.info("Reached end of partition %s at offset %d", msg.partition(), msg.offset())
                else:
                    logger.error("Kafka error: %s", msg.error())
                continue

            records.append((msg.value().decode("utf-8"), msg.topic(), msg.partition(), msg.offset()))

        logger.info("consumed=%d", len(records))
        if not records:
            logger.info("새 메시지가 없다. 적재·커밋 없이 끝낸다.")
            return 0

        before = count_rows(DB_PATH)

        rows = to_rows(records)
        with sqlite3.connect(DB_PATH) as conn:
            ensure_table(conn)
            inserted = insert_rows(conn, rows)

        # 적재(위 with 블록의 commit)가 끝난 "뒤에" offset 을 커밋한다.
        consumer.commit(asynchronous=False)

        after = count_rows(DB_PATH)
        logger.info("consumed=%d parsed=%d inserted=%d duplicates=%d rows_before=%d rows_after=%d",
                    len(records), len(rows), inserted, len(rows) - inserted, before, after)

        # 중복이 무시돼도 정상이므로, 실제로 늘어난 행 수가 inserted 와 같은지만 본다.
        return 0 if after - before == inserted else 1
    finally:
        consumer.close()        # 그룹에서 깔끔하게 빠진다


if __name__ == "__main__":
    sys.exit(main())
