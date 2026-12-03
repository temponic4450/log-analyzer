# Kafka 브로커 Compose 구성 (9주차 1단계)

기준일: 2026-12-03 · 이미지: `apache/kafka:4.4.0` (2026-10-22 배포)

`docker/docker-compose.yml` 에 서비스 두 개를 더했다. 기존 `web-api` 는 그대로다.

| 서비스 | 하는 일 |
|--------|---------|
| `kafka` | 브로커 1대. KRaft 모드라 ZooKeeper 없음. broker 와 controller 를 한 프로세스가 같이 맡는다. |
| `kafka-init` | `kafka` 가 healthy 가 되면 `access-logs` 토픽(파티션 1, 복제 1)을 만들고 종료하는 1회용 컨테이너. |

## 띄우기와 확인

```bash
# 루트에서
docker compose -f docker/docker-compose.yml up -d kafka kafka-init

docker compose -f docker/docker-compose.yml ps -a
#   kafka       Up (healthy)   0.0.0.0:9092->9092
#   kafka-init  Exited (0)     ← 정상. 토픽만 만들고 끝나는 컨테이너다.

docker logs ai_log_analyzer_kafka_init      # Created topic access-logs.
```

Kafka CLI는 브로커 이미지 안 `/opt/kafka/bin` 에 있다. 호스트에 따로 설치하지 않는다.

```bash
K=/opt/kafka/bin

# 토픽 정보: PartitionCount 1, ReplicationFactor 1, Leader 1
docker exec ai_log_analyzer_kafka $K/kafka-topics.sh --bootstrap-server localhost:9092 --describe --topic access-logs

# 넣기: 샘플 로그 3줄
head -3 tests/fixtures/test_access.log | \
  docker exec -i ai_log_analyzer_kafka $K/kafka-console-producer.sh --bootstrap-server kafka:19092 --topic access-logs

# 꺼내기: 처음부터 3줄
docker exec ai_log_analyzer_kafka $K/kafka-console-consumer.sh --bootstrap-server localhost:9092 \
  --topic access-logs --from-beginning --max-messages 3 --timeout-ms 15000

# 파티션 0 의 끝 오프셋 (넣은 줄 수와 같다): access-logs:0:3
docker exec ai_log_analyzer_kafka $K/kafka-get-offsets.sh --bootstrap-server localhost:9092 --topic access-logs
```

위 명령은 2026-12-03 에 실제로 돌려 본 결과다. 3줄을 넣고 3줄을 그대로 꺼냈고, 끝 오프셋은 3이었다.

## 리스너가 셋인 이유

| 이름 | 포트 | 누가 쓰나 | 알려 주는 주소 |
|------|------|-----------|----------------|
| `PLAINTEXT_HOST` | 9092 | 호스트(Mac)에서 도는 producer/consumer 스크립트 | `localhost:9092` |
| `PLAINTEXT` | 19092 | 같은 Compose 네트워크의 컨테이너 | `kafka:19092` |
| `CONTROLLER` | 9093 | KRaft 메타데이터. 밖으로 열지 않는다 | — |

클라이언트는 `bootstrap.servers` 로 처음 붙은 뒤, 브로커가 돌려주는 **advertised listener** 주소로 다시 접속한다.
호스트에게는 `localhost:9092` 를, 컨테이너에게는 `kafka:19092` 를 알려 줘야 둘 다 닿는다.
컨테이너 안의 `localhost` 는 그 컨테이너 자신이라 주소 하나로 둘 다 맞출 수 없다. Ollama 때 `host.docker.internal` 을 쓴 것과 같은 이유다.

2단계 producer, 3단계 consumer 를 **호스트에서** 돌리면 `bootstrap.servers=localhost:9092` 를 쓴다.
나중에 컨테이너로 옮기면 `kafka:19092` 로 바꾼다.

Linux 개발 서버(10.0.200.100)에 올려 다른 PC에서 붙으려면 `PLAINTEXT_HOST` 의 advertised 주소를 `10.0.200.100:9092` 로 바꿔야 한다. 지금 값은 Mac 로컬용이다.

## 브로커 1대라서 바꾼 값

- `KAFKA_OFFSETS_TOPIC_REPLICATION_FACTOR: 1` — 컨슈머 그룹의 오프셋을 담는 내부 토픽 `__consumer_offsets`. 기본 3이면 브로커 1대에서 만들 수 없어 컨슈머 그룹이 동작하지 않는다.
- `KAFKA_TRANSACTION_STATE_LOG_*: 1` — 트랜잭션 내부 토픽. 같은 이유.
- `KAFKA_GROUP_INITIAL_REBALANCE_DELAY_MS: 0` — 컨슈머가 붙을 때 기다리는 시간(기본 3초)을 없앤다. 학습용.
- `KAFKA_AUTO_CREATE_TOPICS_ENABLE: "false"` — 토픽 이름을 잘못 쳐도 새 토픽이 몰래 생기지 않게 한다. 토픽은 `kafka-init` 만 만든다.

## 알아 둘 것

- 볼륨을 두지 않았다. `docker compose rm` 이나 `down` 으로 컨테이너를 지우면 토픽 안 메시지도 사라진다. 다시 `up` 하면 빈 `access-logs` 가 생긴다. 학습 중 초기화가 쉬워서 일부러 이렇게 뒀다.
- 컨슈머 실행 시 `KIP-848 ... group.protocol=consumer` 안내가 한 줄 나온다. 경고가 아니라 새 리밸런스 프로토콜 안내다. 이번 범위에서는 무시한다.
- Compose 파일 맨 위 `version: '3.8'` 은 이제 쓰이지 않는다는 경고가 나온다. 동작에는 영향이 없다.

## 다음: 2단계 producer (직접 작성)

- 위치 예시: `etl/producer.py` (consumer 가 `from parser import ...` 를 쓰므로 같은 폴더가 편하다)
- 할 일: `tests/fixtures/test_access.log` 를 한 줄씩 읽어 `access-logs` 에 보낸다. 끝에 `flush()`.
- 확인: `kafka-get-offsets.sh` 의 끝 오프셋이 `wc -l tests/fixtures/test_access.log` 와 같은지.
- 라이브러리 후보 (2026-12-03 PyPI 기준):
  - `confluent-kafka` 2.16.2 — librdkafka(C) 기반. 현업에서 많이 쓴다. `Producer({"bootstrap.servers": "localhost:9092"})`, `produce()`, `flush()`.
  - `kafka-python` 3.0.13 — 순수 Python. 코드가 짧다.
  - 둘 중 하나만 고르면 된다. 고르면 `pandas` 처럼 ETL 전용으로 `.venv` 에만 설치하고 `api/requirements.txt` 에는 넣지 않는다.

참고: [apache/kafka Docker Hub](https://hub.docker.com/r/apache/kafka), [Docker 가이드: Kafka](https://docs.docker.com/guides/kafka/)
