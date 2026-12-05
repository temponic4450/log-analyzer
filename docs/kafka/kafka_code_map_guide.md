# Kafka 기초와 내 코드 매핑 가이드

대상: Kafka 를 처음 써 보는 개발자  
기준: log-analyzer 9주차 코드 (`docker/docker-compose.yml`, `etl/producer.py`, `etl/consumer.py`)  
읽는 법: 1장 그림 한 장으로 전체를 잡고, 2장에서 용어를 익힌 뒤, 3–6장에서 각 용어가 내 파일의 몇 행인지 따라간다.  
함께 볼 문서: `kafka_architecture_guide.md` (설정 파일·bin 스크립트 상세), `kafka_compose_setup.md`, `kafka_producer_guide.md`

---

## 1. 한 장 요약

![전체 구조: Mac 의 파이썬 코드와 Docker 의 Kafka](assets/kafka_big_picture.png)

로그 한 줄이 DB 에 들어가기까지 8단계다.

1. `producer.py` 가 `test_access.log` 를 한 줄씩 읽는다.
2. 각 줄을 메시지로 만들어 `localhost:9092` 의 브로커로 보낸다 (produce).
3. 브로커는 토픽 `access-logs` 의 파티션 0 맨 끝에 붙이고 번호(offset)를 매긴다.
4. `consumer.py` 가 같은 주소로 붙어 메시지를 꺼낸다 (poll).
5. `LogParser.parse_line` 으로 줄을 컬럼으로 나눈다.
6. `etl/logs.db` 에 `INSERT OR IGNORE` 로 넣는다.
7. DB 적재가 끝난 뒤 "어디까지 읽었는지"를 브로커에 저장한다 (commit).
8. FastAPI 가 DB 를 조회한다.

핵심은 쓰는 쪽과 읽는 쪽이 서로를 모른다는 것이다. 둘이 공유하는 것은 브로커 주소, 토픽 이름, 메시지 형식(로그 한 줄 문자열) 세 가지뿐이다. 그래서 producer 를 멈춰도 consumer 는 쌓인 것을 계속 읽을 수 있고, consumer 가 죽어 있어도 producer 는 계속 보낼 수 있다. 메시지는 브로커가 들고 있다.

### 왜 파일 → DB 를 바로 하지 않고 Kafka 를 끼우나

| | `run.py` (직접 적재) | Kafka 경유 |
|---|---|---|
| 연결 | 읽는 코드가 DB 까지 직접 씀 | 쓰는 쪽과 읽는 쪽이 분리됨 |
| 한쪽이 죽으면 | 전체가 멈춤 | 메시지는 브로커에 남고, 살아나면 이어서 처리 |
| 다시 처리 | 파일을 다시 읽어야 함 | offset 을 되감으면 같은 메시지를 다시 읽음 |
| 읽는 쪽 추가 | 코드 수정 | 다른 group.id 로 consumer 를 하나 더 띄우면 됨 |

---

## 2. 기본 개념 9개

| 개념 | 한 줄 정의 | 이 프로젝트에서 | 어디에 |
|---|---|---|---|
| 브로커 (Broker) | 메시지를 받아 디스크에 저장하고 꺼내 주는 서버 | 컨테이너 `ai_log_analyzer_kafka` 1대 | compose 51행 |
| 컨트롤러 (Controller) | 토픽·파티션·브로커 목록 같은 메타데이터 관리자 | 같은 프로세스가 겸임 (KRaft) | compose 58행 `PROCESS_ROLES` |
| 토픽 (Topic) | 메시지를 담는 이름 붙은 통 | `access-logs` | compose 86–88행, 코드의 `TOPIC` |
| 파티션 (Partition) | 토픽을 나눈 조각. 각각 순서 있는 로그 | 1개 (파티션 0) | compose 88행 `--partitions 1` |
| 오프셋 (Offset) | 파티션 안에서 메시지의 번호 (0부터) | 0 ~ 299 (producer 3번 실행) | consumer 168행 `msg.offset()` |
| 프로듀서 (Producer) | 토픽에 메시지를 쓰는 클라이언트 | `etl/producer.py` | producer 48행 |
| 컨슈머 (Consumer) | 토픽에서 메시지를 읽는 클라이언트 | `etl/consumer.py` | consumer 140행 |
| 컨슈머 그룹 (Group) | 같이 일하는 컨슈머 묶음. 읽은 위치를 그룹 단위로 기억 | `log-etl` | consumer 142행 `group.id` |
| 커밋 (Commit) | "이 그룹은 여기까지 처리했다" 를 브로커에 저장 | DB 적재 후 수동 커밋 | consumer 183행 |

### 2.1 토픽은 "지우지 않는 로그 파일" 이다

![파티션, offset, 커밋 위치, LAG](assets/kafka_offsets.png)

- 메시지는 파티션 끝에만 붙는다 (append-only). 읽어도 지워지지 않는다. 지워지는 것은 보존 기간(기본 7일)이 지났을 때다.
- 그래서 큐(RabbitMQ 등)와 다르다. 큐는 꺼내면 사라지지만, Kafka 는 각 그룹이 "어디까지 읽었는지" 만 따로 저장한다.
- 커밋 값은 "다음에 읽을 번호" 다. 299 까지 처리했으면 300 을 저장한다.
- LAG = LOG-END-OFFSET - 커밋된 offset. 아직 처리 못 한 메시지 수다. 운영에서 가장 많이 보는 지표다.

### 2.2 컨슈머 그룹은 "책갈피" 다

같은 토픽을 여러 그룹이 각자 읽을 수 있고, 그룹마다 책갈피(커밋 offset)가 따로 있다.

- `log-etl` 그룹이 300 까지 읽었어도, 새 그룹 `log-stats` 를 만들면 그 그룹은 `auto.offset.reset=earliest` 에 따라 0부터 읽는다.
- 그룹 안의 컨슈머가 여러 개면 파티션을 나눠 맡는다. 지금은 파티션이 1개라 컨슈머를 2개 띄워도 1개만 일한다 (다음 공부 주제).
- 책갈피는 브로커의 내부 토픽 `__consumer_offsets` 에 저장된다. 그래서 compose 65행에서 그 토픽의 복제 수를 1로 낮췄다.

### 2.3 KRaft: ZooKeeper 가 없는 Kafka

예전 Kafka 는 메타데이터를 ZooKeeper 라는 별도 시스템에 두었다. Kafka 4.x 는 ZooKeeper 를 완전히 없앴고, 컨트롤러 역할의 Kafka 노드들이 Raft 합의로 메타데이터를 관리한다. 이것이 KRaft 다. 우리 구성은 노드 1대가 broker 와 controller 를 같이 맡는다. 실습용으로는 충분하지만, 이 노드가 죽으면 전체가 멈춘다 (운영은 컨트롤러 3대 이상).

---

## 3. docker-compose.yml ↔ Kafka 구성요소

### 3.1 kafka 서비스 (51–75행)

| 행 | 설정 | 뜻 |
|---|---|---|
| 52 | `image: apache/kafka:4.4.0` | Apache 공식 이미지. 컨테이너 안 경로는 `/opt/kafka` |
| 55 | `ports: "9092:9092"` | Mac 의 9092 를 컨테이너 9092 로 연결. 그래서 Mac 의 Python 이 `localhost:9092` 로 붙는다 |
| 57 | `KAFKA_NODE_ID: 1` | 클러스터 안에서 이 노드의 번호 |
| 58 | `KAFKA_PROCESS_ROLES: broker,controller` | 한 프로세스가 두 역할을 겸함 |
| 59 | `KAFKA_LISTENERS` | 컨테이너가 실제로 여는 포트 3개 (3.2절) |
| 60 | `KAFKA_ADVERTISED_LISTENERS` | 클라이언트에게 "이 주소로 다시 붙어라" 라고 알려 주는 주소 |
| 63 | `KAFKA_CONTROLLER_QUORUM_VOTERS: 1@kafka:9093` | 컨트롤러 투표 참가자 목록. 노드 1번, 주소 kafka:9093 |
| 65–67 | `*_REPLICATION_FACTOR: 1` 등 | 내부 토픽 복제 수. 기본값 3 은 브로커 1대로 못 맞춰서 그룹이 동작하지 않는다 |
| 68 | `GROUP_INITIAL_REBALANCE_DELAY_MS: 0` | 컨슈머가 붙으면 기다리지 않고 바로 파티션을 배정 |
| 69 | `AUTO_CREATE_TOPICS_ENABLE: "false"` | 오타 난 토픽 이름으로 보내도 새 토픽이 생기지 않게 막음 |
| 70–74 | `healthcheck` | 브로커가 요청에 응답하면 healthy. kafka-init 이 이걸 기다린다 |

환경변수 이름 규칙: `KAFKA_` 를 떼고, `_` 를 `.` 으로, 소문자로 바꾸면 `server.properties` 의 키가 된다. 예: `KAFKA_AUTO_CREATE_TOPICS_ENABLE` → `auto.create.topics.enable`.

### 3.2 리스너 3개: 누가 어느 문으로 들어오나

![리스너 구조](assets/kafka_listeners.png)

| 리스너 | 컨테이너 포트 | 알려 주는 주소 | 누가 씀 |
|---|---|---|---|
| PLAINTEXT_HOST | 9092 | `localhost:9092` | Mac 의 `producer.py`, `consumer.py` |
| PLAINTEXT | 19092 | `kafka:19092` | 같은 Compose 네트워크의 컨테이너 (`kafka-init`) |
| CONTROLLER | 9093 | (알려 주지 않음) | KRaft 컨트롤러끼리 |

왜 둘로 나누나: 클라이언트는 처음 접속한 뒤 브로커가 알려 준 주소(advertised)로 다시 접속한다. Mac 에게 `kafka:19092` 를 알려 주면 Mac 은 `kafka` 라는 이름을 모른다. 컨테이너에게 `localhost:9092` 를 알려 주면 그 컨테이너 자신을 가리킨다. 그래서 바라보는 쪽마다 다른 문을 연다.

### 3.3 kafka-init 서비스 (79–89행)

- `depends_on … condition: service_healthy` (83–84행): 브로커가 healthy 가 된 뒤에 실행.
- `kafka-topics.sh --create --if-not-exists --topic access-logs --partitions 1 --replication-factor 1` (86–88행): 토픽을 만들고 끝나는 1회용 컨테이너. `--if-not-exists` 라 `compose up` 을 다시 해도 에러가 안 난다.
- `--bootstrap-server kafka:19092`: 컨테이너라서 컨테이너용 문(19092)으로 붙는다.

### 3.4 데이터는 어디에 저장되나

`log.dirs` 를 따로 주지 않아서 기본값 `/tmp/kafka-logs` (컨테이너 안)에 저장된다. 볼륨이 없으므로 `docker compose down` 을 하면 토픽, 메시지, 그룹 커밋이 모두 사라진다. `stop` / `start` 는 컨테이너를 지우지 않아서 남는다. 영구 보존이 필요하면 볼륨을 붙인다 (다음 과제).

---

## 4. producer.py ↔ Kafka 개념

![producer 흐름](assets/kafka_producer_flow.png)

| 행 | 코드 | Kafka 개념 |
|---|---|---|
| 20–21 | `TOPIC`, `BOOTSTRAP = localhost:9092` | 토픽 이름, 처음 붙을 브로커 주소 (bootstrap) |
| 48–51 | `Producer({"bootstrap.servers", "acks": "all"})` | 프로듀서 생성. `acks=all`: 리더와 동기화된 복제본이 모두 저장해야 성공 응답 |
| 64–69 | `producer.produce(topic, value, key=None, callback)` | 메시지 1개 전송 요청. value 는 bytes. key 가 없으면 파티션을 라이브러리가 고른다 |
| 30–42 | `on_delivery(err, msg)` | 전송 결과 콜백. 성공이면 `msg.partition()`, `msg.offset()` 으로 저장 위치를 알 수 있다 |
| 71 | `producer.poll(0)` | 쌓인 콜백을 처리. 안 부르면 콜백이 밀리고 내부 큐가 찬다 |
| 74 | `producer.flush(10)` | 남은 메시지가 다 전송(또는 실패)될 때까지 최대 10초 대기. 반환값 = 못 보낸 개수 |
| 80 | `return 1 if read != delivered` | 보낸 줄 수와 성공 수가 다르면 실패 종료 |

초보자가 가장 많이 틀리는 점: `produce()` 가 돌아왔다고 보낸 것이 아니다. 라이브러리(librdkafka) 내부 큐에 넣었을 뿐이다. 실제 결과는 콜백으로 오고, 콜백은 `poll()` 이나 `flush()` 를 부를 때만 실행된다. 그래서 `flush()` 없이 프로그램이 끝나면 메시지가 사라질 수 있다.

### key 를 None 으로 둔 의미

- key 가 있으면 `hash(key) % 파티션 수` 로 파티션이 정해진다. 같은 key 는 항상 같은 파티션 → 그 key 안에서는 순서가 보장된다.
- key 가 None 이면 라이브러리가 알아서 고른다. 지금은 파티션이 1개라 차이가 없다.
- 나중에 파티션을 늘리고 "같은 IP 의 로그는 순서대로" 가 필요하면 key 에 IP 를 넣는다.

---

## 5. consumer.py ↔ Kafka 개념

![consumer 흐름과 죽는 지점](assets/kafka_consumer_flow.png)

| 행 | 코드 | Kafka 개념 |
|---|---|---|
| 46–47 | `BOOTSTRAP`, `GROUP_ID = "log-etl"` | 브로커 주소, 컨슈머 그룹 이름 |
| 140–145 | `Consumer({...})` | 컨슈머 생성 |
| 142 | `group.id` | 같은 그룹이면 커밋 위치를 공유. 다시 실행하면 이어서 읽는다 |
| 143 | `auto.offset.reset: earliest` | 이 그룹의 커밋 기록이 없을 때만 적용. 맨 앞(0)부터 읽는다. `latest` 면 지금 이후 메시지만 |
| 144 | `enable.auto.commit: False` | 자동 커밋을 끔. 처리 성공 뒤에 직접 커밋하려고 |
| 146 | `subscribe([TOPIC])` | 그룹에 가입하고 파티션을 배정받음 (리밸런스) |
| 154 | `consumer.poll(1.0)` | 메시지 1개를 최대 1초 기다려 꺼냄. 없으면 None |
| 162 | `KafkaError._PARTITION_EOF` | 파티션 끝 도달 알림. 에러가 아니라 정보 |
| 168 | `msg.topic(), msg.partition(), msg.offset()` | 메시지의 주소. 이 셋이면 메시지 하나가 유일하게 정해진다 |
| 179–180 | `ensure_table()`, `insert_rows()` | DB 적재. `with` 블록이 끝날 때 SQLite commit |
| 183 | `consumer.commit(asynchronous=False)` | Kafka 커밋. 적재가 끝난 "뒤에" 동기로 저장 |
| 192 | `consumer.close()` | 그룹에서 정상 탈퇴. 안 하면 브로커가 세션 타임아웃까지 기다린다 |

### 5.1 커밋 순서가 전달 보장을 정한다

| 순서 | 죽는 시점 | 결과 | 이름 |
|---|---|---|---|
| 커밋 → 적재 | 커밋 후 적재 전 | 다시 안 읽음 → 유실 | at-most-once |
| **적재 → 커밋 (지금)** | 적재 후 커밋 전 | 다시 읽음 → 중복 가능 | **at-least-once** |
| 적재와 커밋을 한 트랜잭션 | — | 정확히 한 번 | exactly-once |

유실보다 중복이 낫다. 중복은 받는 쪽에서 걸러낼 수 있지만 유실은 되돌릴 수 없다. 그래서 적재 → 커밋 순서를 택하고, 중복은 DB 에서 막았다.

### 5.2 중복을 DB 에서 막는 방법 (멱등 적재)

- `logs` 테이블에 `kafka_topic`, `kafka_partition`, `kafka_offset` 컬럼을 두고 `ux_logs_kafka` UNIQUE 인덱스를 건다 (consumer 75–108행).
- `INSERT OR IGNORE` (115행): 이미 같은 (topic, partition, offset) 이 있으면 조용히 건너뛴다.
- 그래서 같은 메시지를 몇 번 다시 읽어도 DB 에는 한 번만 남는다. 이렇게 "여러 번 해도 결과가 같은" 성질을 멱등(idempotent)이라 한다.
- 막지 못하는 것: producer 를 다시 돌리면 같은 줄이 새 offset 으로 또 들어간다. Kafka 입장에서는 다른 메시지다. 이건 producer 쪽에서 key 로 풀 과제다.

---

## 6. 실행 순서와 확인 명령

```
# 1) Kafka 띄우기 (루트에서)
docker compose -f docker/docker-compose.yml up -d kafka kafka-init

# 2) 토픽 확인
docker exec ai_log_analyzer_kafka /opt/kafka/bin/kafka-topics.sh \
  --bootstrap-server localhost:9092 --describe --topic access-logs

# 3) 보내기 → 읽기
cd etl && ../.venv/bin/python producer.py
../.venv/bin/python consumer.py

# 4) 그룹의 커밋 위치와 LAG
docker exec ai_log_analyzer_kafka /opt/kafka/bin/kafka-consumer-groups.sh \
  --bootstrap-server localhost:9092 --describe --group log-etl

# 5) 책갈피 되감기 (재처리 실습, consumer 가 꺼져 있을 때만)
docker exec ai_log_analyzer_kafka /opt/kafka/bin/kafka-consumer-groups.sh \
  --bootstrap-server localhost:9092 --group log-etl --topic access-logs \
  --reset-offsets --to-earliest --execute
```

4) 의 출력에서 볼 열: `CURRENT-OFFSET` (커밋 위치), `LOG-END-OFFSET` (다음 번호), `LAG` (남은 수).

---

## 7. 자주 헷갈리는 것

- `produce()` 성공 = 전송 성공? 아니다. 콜백에서 `err is None` 이어야 성공이다.
- `auto.offset.reset` 은 매번 처음부터 읽게 하는 설정? 아니다. 그룹의 커밋 기록이 없을 때만 쓰인다. 두 번째 실행부터는 커밋 위치에서 이어 읽는다.
- 메시지를 읽으면 토픽에서 지워진다? 아니다. 보존 기간이 지나야 지워진다. 다른 그룹은 같은 메시지를 또 읽을 수 있다.
- 커밋 offset 300 은 300번을 읽었다는 뜻? 아니다. 다음에 읽을 번호가 300 이라는 뜻이다.
- 컨슈머를 2개 띄우면 2배 빨라진다? 파티션이 1개면 아니다. 한 파티션은 그룹 안에서 컨슈머 1개만 맡는다.
- Mac 에서 `kafka:19092` 로 붙으면? 이름을 못 찾는다. Mac 은 `localhost:9092`, 컨테이너는 `kafka:19092`.

---

## 8. 다음에 공부할 것

| 주제 | 지금 코드에서 바뀌는 곳 |
|---|---|
| 파티션 늘리기와 리밸런스 | compose 88행 `--partitions 3`, consumer 를 2개 띄워 배정 확인 |
| producer 쪽 중복 막기 | producer 67행 key 에 파일명+줄 번호, idempotent producer 설정 |
| 보존과 볼륨 | compose 에 `KAFKA_LOG_DIRS` + volume, `retention.ms` |
| 전달 보장 심화 | acks 값 비교, `enable.idempotence`, 트랜잭션 |
