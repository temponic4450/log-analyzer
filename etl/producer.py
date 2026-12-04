"""9주차 2단계: test_access.log 를 한 줄씩 Kafka 토픽 access-logs 로 보내는 producer.

빈칸 채우기용 뼈대. TODO 를 직접 채운다. 자세한 설명은 docs/kafka/kafka_producer_guide.md.
실행: cd etl && ../.venv/bin/python producer.py
"""
import logging
import os
import sys
from pathlib import Path

from confluent_kafka import Producer

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

# 2026-12-04 23:21:06 +0900
# 설정값은 한곳에 모은다. 브로커 주소는 환경변수로 바꿀 수 있게 하고, 기본값은 Mac 에서 붙는 localhost:9092.
HERE = Path(__file__).resolve().parent
LOG_PATH = HERE.parent / "tests" / "fixtures" / "test_access.log"
TOPIC = "access-logs"
BOOTSTRAP = os.getenv("KAFKA_BOOTSTRAP", "localhost:9092")

# 2026-12-04 23:21:06 +0900
# 전송 결과를 세는 카운터. 콜백 함수 안에서 값을 바꾸기 위해 dict 로 둔다.
stats = {"delivered": 0, "failed": 0}


# 2026-12-04 23:21:06 +0900
# delivery 콜백: 브로커가 메시지를 받았거나(성공) 최종 실패했을 때 poll()/flush() 안에서 불린다.
def on_delivery(err, msg) -> None:
    # TODO 1: err 가 None 이 아니면 failed 를 1 올리고 logger.error 로 err 를 남긴다.
    if err is not None :
        stats["failed"] += 1
        logger.error("Delivery failed for message: %s", err)
    # TODO 2: 성공이면 delivered 를 1 올린다.
    #         (확인용) msg.topic(), msg.partition(), msg.offset() 을 debug 로 찍어 봐도 좋다.
    else :
        stats["delivered"] += 1
        # 2026-12-04 23:37:00 +0900
        # 리뷰 반영: offset 포맷 %a → %d, 오타 deliverd 수정, 빈칸용 pass 제거
        logger.debug("Message delivered to topic %s [%d] at offset %d", msg.topic(), msg.partition(), msg.offset())


# 2026-12-04 23:21:06 +0900
# 메인 흐름: Producer 생성 → 파일을 한 줄씩 produce → flush → 결과 검증.
def main() -> int:
    # TODO 3: Producer 를 만든다. 설정 dict 에 bootstrap.servers 와 acks 를 넣는다.
    producer = Producer({
        "bootstrap.servers": BOOTSTRAP,
        "acks": "all"
    })
    
    read = 0
    with LOG_PATH.open(encoding="utf-8") as f:
        for line in f:
            # TODO 4: 줄 끝 개행을 지우고, 빈 줄이면 continue.
            line = line.rstrip("\n")
            if not line:
                continue
            # TODO 5: read 를 1 올리고, TOPIC 으로 produce 한다.
            #         value 는 bytes 여야 한다. on_delivery 에 위 콜백을 넘긴다.
            #         key 를 줄지(None / 클라이언트 IP) 정하고, 이유를 주석으로 남긴다.
            read += 1
            producer.produce(
                topic=TOPIC,
                value=line.encode("utf-8"),
                key=None,  # 클라이언트 IP를 key로 사용하면 같은 IP는 같은 파티션에 들어가지만, 여기서는 단순히 로그를 보내는 것이므로 None으로 설정
                callback=on_delivery
            )
            # TODO 6: 쌓인 콜백을 처리하도록 producer.poll(0) 을 부른다.
            producer.poll(0)

    # TODO 7: producer.flush(10) 을 부르고 반환값(아직 못 보낸 개수)을 remaining 에 담는다.
    remaining = producer.flush(10)

    logger.info("read=%d delivered=%d failed=%d remaining=%s",
                read, stats["delivered"], stats["failed"], remaining)

    # TODO 8: read 와 delivered 가 다르면 1, 같으면 0 을 반환한다.
    return 1 if read != stats["delivered"] else 0


if __name__ == "__main__":
    sys.exit(main())
