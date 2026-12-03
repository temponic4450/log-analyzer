# 9주차 2단계: Producer 작성 가이드

`etl/producer.py`는 ian이 직접 작성한다. 이 문서는 필요한 개념, API, 요구사항, 검증 방법만 담는다. 완성 코드는 넣지 않았다.

## 0. 준비

```bash
# 루트에서. 기존 .venv는 지우고 3.14로 다시 만든다.
rm -rf .venv
uv venv --python 3.14 .venv
uv pip install --python .venv/bin/python -r api/requirements.txt pandas confluent-kafka
.venv/bin/python -c "import confluent_kafka as c; print(c.version(), c.libversion())"
# 기대값: 2.16.x, ('2.16.x', ...)

# Kafka 브로커 + 토픽(access-logs) 띄우기
docker compose -f docker/docker-compose.yml up -d kafka kafka-init
docker logs ai_log_analyzer_kafka_init   # "Created topic access-logs." 또는 이미 있음
```

### 왜 confluent-kafka인가

| 라이브러리 | 특징 | 판단 |
|---|---|---|
| `confluent-kafka` 2.16.2 | C 라이브러리 librdkafka를 감싼 것. Confluent가 관리. Python 3.14 macOS arm64 wheel 있음 | **사용** |
| `kafka-python` 3.0.x | 순수 Python. 설치는 쉽지만 커뮤니티 관리 | 학습용으로도 무방하나 실무 표준은 위쪽 |

클라우드에서 Python 3.14.6 + confluent-kafka 2.16.2로 이 프로젝트의 apache/kafka:4.4.0 브로커에 produce/consume이 되는 것을 확인했다.

## 1. 알아야 할 개념 5가지

1. **bootstrap.servers** — 처음 붙을 주소. Mac에서 돌리므로 `localhost:9092`(PLAINTEXT_HOST 리스너). 컨테이너 안에서 돌리면 `kafka:19092`.
2. **produce()는 비동기** — 호출하면 메모리 버퍼에 넣고 바로 돌아온다. 실제 전송은 백그라운드 스레드가 한다. 그래서 `produce()`가 에러 없이 끝났다고 브로커에 들어간 게 아니다.
3. **delivery callback(on_delivery)** — 브로커가 받았는지(또는 최종 실패했는지)를 알려 주는 함수. `callback(err, msg)` 형태. `err`가 None이면 성공이고 `msg.topic()`, `msg.partition()`, `msg.offset()`을 볼 수 있다.
4. **poll()과 flush()** — 콜백은 `poll()`이나 `flush()`를 부를 때 실행된다.
   - 루프 안에서 `producer.poll(0)`: 쌓인 콜백 처리(대기 없음). 안 부르면 버퍼가 차서 `BufferError`가 날 수 있다.
   - 끝에서 `producer.flush(timeout)`: 버퍼가 빌 때까지 기다림. **반환값은 아직 못 보낸 메시지 수**다. 0이어야 정상.
5. **key와 파티션** — key가 같으면 같은 파티션으로 간다(순서 보장 단위). 지금 토픽은 파티션 1개라 결과는 같지만, 클라이언트 IP를 key로 주면 나중에 파티션을 늘려도 IP별 순서가 유지된다. key 없이(None) 보내도 이번 단계 요구사항은 만족한다. 어떤 걸 고를지와 그 이유를 주석으로 남겨 두면 면접에서 설명하기 좋다.

value와 key는 bytes여야 한다. 문자열이면 `.encode("utf-8")`.

## 2. 사용할 API (요약)

```python
from confluent_kafka import Producer

conf = {"bootstrap.servers": "localhost:9092", "acks": "all"}   # 필요한 설정만
producer = Producer(conf)

producer.produce(topic, value=b"...", key=None, on_delivery=콜백함수)
producer.poll(0)
remaining = producer.flush(10)   # 초 단위 timeout, 반환값 = 미전송 개수
```

`acks=all`: 리더가 ISR 전체의 기록을 확인한 뒤 성공 응답. 브로커가 1대라 지금은 차이가 거의 없지만, 운영 기본값으로 명시해 두는 습관을 들인다.

## 3. 요구사항 (producer.py가 해야 할 일)

- [ ] 경로는 `run.py`처럼 `Path(__file__).resolve().parent` 기준으로 `tests/fixtures/test_access.log`를 찾는다.
- [ ] 파일을 한 줄씩 읽어서 줄 끝 개행을 지우고, 빈 줄은 건너뛴다.
- [ ] 각 줄을 토픽 `access-logs`에 보낸다.
- [ ] 콜백에서 성공 건수와 실패 건수를 센다. 실패는 에러 내용을 `logging`으로 남긴다.
- [ ] 마지막에 `flush()`하고, 읽은 줄 수 / 성공 수 / 실패 수 / flush 반환값을 출력한다.
- [ ] 읽은 줄 수 ≠ 성공 수이면 종료 코드 1로 끝낸다(`sys.exit(1)`). 나중에 스케줄러나 CI가 실패를 알아챌 수 있게.
- [ ] 브로커 주소와 토픽 이름은 상수 또는 환경변수(`KAFKA_BOOTSTRAP`, 기본값 `localhost:9092`)로 둔다. 하드코딩을 여러 군데 흩뿌리지 않는다.
- [ ] CLAUDE.md 규칙대로 새 블록 위에 `date '+%Y-%m-%d %H:%M:%S %z'` 시각 주석을 단다.

선택(시간 되면):
- 파일 경로를 `argparse`로 바꿀 수 있게 하기.
- `linger.ms`, `batch.size` 같은 배치 설정이 무엇을 하는지 찾아보고 주석으로 정리.

## 4. 실행과 검증

```bash
cd etl && ../.venv/bin/python producer.py
# 기대: read=100 delivered=100 failed=0 (fixture가 100줄)
```

브로커 쪽에서도 확인한다. 클라이언트 출력만 믿지 않는 습관.

```bash
# 토픽의 마지막 offset(= 지금까지 쌓인 메시지 수, 파티션 1개 기준)
docker exec ai_log_analyzer_kafka /opt/kafka/bin/kafka-get-offsets.sh \
  --bootstrap-server localhost:9092 --topic access-logs
# 출력 예: access-logs:0:100

# 앞의 3건 눈으로 보기
docker exec ai_log_analyzer_kafka /opt/kafka/bin/kafka-console-consumer.sh \
  --bootstrap-server localhost:9092 --topic access-logs \
  --from-beginning --max-messages 3
```

**한 번 더 실행해 보기**: producer를 두 번 돌리면 offset이 200이 된다. Kafka는 같은 내용이라고 중복을 걸러 주지 않는다. 이 중복을 3단계 consumer에서 어떻게 다룰지(덮어쓰기, 고유 키, offset 기준 처리)가 3단계의 핵심 질문이다.

토픽을 비우고 다시 시작하고 싶으면:

```bash
docker compose -f docker/docker-compose.yml down -v   # 볼륨 없이 띄웠으므로 컨테이너 삭제로 데이터도 사라짐
docker compose -f docker/docker-compose.yml up -d kafka kafka-init
```

## 5. 자가 점검 질문 (리뷰 때 물어볼 것)

1. `produce()` 직후에 프로그램이 끝나면 메시지는 어떻게 되나?
2. `flush()` 반환값이 0이 아니면 무슨 뜻이고, 어떻게 처리했나?
3. key를 무엇으로 정했고 왜 그렇게 했나?
4. 브로커가 꺼져 있을 때 producer를 돌리면 어떤 일이 생기나? (직접 해 보기: `docker stop ai_log_analyzer_kafka` 후 실행)
5. 같은 파일을 두 번 보내면 무엇이 문제이고, 어느 단계에서 막을 것인가?

다 쓰면 리뷰를 요청한다. 리뷰는 위 요구사항 체크리스트와 질문 기준으로 본다.

## 참고

- confluent-kafka Python 문서: https://docs.confluent.io/kafka-clients/python/current/overview.html
- PyPI confluent-kafka: https://pypi.org/project/confluent-kafka/
