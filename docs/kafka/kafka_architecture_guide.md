# 지금 Compose 구성으로 보는 Kafka 아키텍처

기준일: 2026-12-04 · 이미지: `apache/kafka:4.4.0` (Kafka 4.4.0, JDK 25) · 기준 파일: `docker/docker-compose.yml`

이 문서는 우리 저장소의 `kafka` / `kafka-init` 서비스를 실제로 띄워서 확인한 내용을 바탕으로 쓴 공부용 정리다.
문서 안의 출력은 모두 2026-12-04 에 클라우드에서 같은 compose 파일로 띄워 실제로 받은 값이다.

읽는 순서

1. [큰 그림](#1-큰-그림) — 지금 구성이 그리는 아키텍처
2. [구성 요소 하나씩](#2-구성-요소-하나씩) — 브로커·컨트롤러, KRaft, 토픽·파티션·오프셋, 컨슈머 그룹, 리스너
3. [컨테이너가 뜨는 순서](#3-컨테이너가-뜨는-순서-환경변수가-properties-가-되기까지) — 환경변수가 `server.properties` 가 되기까지
4. [`/opt/kafka/config` 파일들](#4-optkafkaconfig-파일들) — properties 설명과 compose 매핑표
5. [로그 디렉터리 `/tmp/kafka-logs`](#5-로그-디렉터리-tmpkafka-logs) — 디스크에 실제로 무엇이 생기나
6. [`/opt/kafka/bin` 스크립트](#6-optkafkabin-스크립트) — 용도별 정리
7. [실습 순서](#7-실습-순서) — 그대로 따라 치는 명령
8. [정리 퀴즈](#8-정리-퀴즈)

---

## 1. 큰 그림

```
 호스트(Mac)                                   Docker Compose 네트워크 (docker_default)
┌─────────────────────────┐        ┌──────────────────────────────────────────────────────────────┐
│                         │        │  컨테이너 ai_log_analyzer_kafka   (KAFKA_NODE_ID=1)            │
│  etl/producer.py        │        │ ┌──────────────────────────────────────────────────────────┐ │
│  etl/consumer.py        │ 9092   │ │  Kafka 프로세스 1개 = broker + controller (combined 모드)  │ │
│  bootstrap.servers=     │───────▶│ │                                                          │ │
│    localhost:9092       │ :9092  │ │  [리스너]                                                 │ │
│                         │        │ │   PLAINTEXT_HOST :9092  ← 호스트용, 광고 localhost:9092   │ │
└─────────────────────────┘        │ │   PLAINTEXT      :19092 ← 컨테이너용, 광고 kafka:19092    │ │
                                   │ │   CONTROLLER     :9093  ← KRaft 투표용, 밖으로 안 열림     │ │
                                   │ │                                                          │ │
 컨테이너 ai_log_analyzer_kafka_init│ │  [Controller 역할]  KRaft 쿼럼 투표자 1명 (1@kafka:9093)  │ │
┌─────────────────────────┐        │ │     메타데이터 로그 __cluster_metadata-0 에 클러스터 상태 기록│ │
│ kafka-topics.sh --create│ 19092  │ │                                                          │ │
│ --topic access-logs     │───────▶│ │  [Broker 역할]  클라이언트 요청 처리, 파티션 리더          │ │
│ (만들고 Exit 0)          │        │ │     topic access-logs ── partition 0 (Leader 1, ISR [1])  │ │
└─────────────────────────┘        │ │     internal __consumer_offsets 0..49 (컨슈머 그룹 위치)   │ │
                                   │ └───────────────┬──────────────────────────────────────────┘ │
                                   │                 │ 디스크 쓰기                                  │
                                   │   /tmp/kafka-logs/  (컨테이너 쓰기 레이어, 볼륨 아님)            │
                                   │     ├─ meta.properties          cluster.id, node.id           │
                                   │     ├─ __cluster_metadata-0/    KRaft 메타데이터 로그          │
                                   │     ├─ access-logs-0/           우리 메시지 (.log/.index)     │
                                   │     └─ __consumer_offsets-0..49/ 그룹별 커밋 오프셋           │
                                   └──────────────────────────────────────────────────────────────┘
```

메시지가 흐르는 길만 따로 보면 이렇다.

```
test_access.log ──▶ producer ──(send)──▶ access-logs / partition 0
                                         offset: 0 1 2 3 4 ...  (append-only 로그, 계속 뒤에 붙는다)
                                                         ▲
                                     consumer group ─────┘  "나는 offset 3 까지 읽었다"를
                                     (group.id)              __consumer_offsets 에 커밋
                                                         │
                                                         ▼
                                              LogParser + ETL → SQLite → FastAPI
```

한 문장으로: **브로커 1대가 컨트롤러까지 겸하는 KRaft 단일 노드 클러스터에, 파티션 1개·복제 1개짜리 토픽 `access-logs` 하나가 있는 구성**이다.
운영 환경이라면 컨트롤러 3대 이상, 브로커 3대 이상, 복제 3으로 나누는 것을 한 프로세스로 접어 놓은 학습용 모양이다.

---

## 2. 구성 요소 하나씩

### 2.1 노드, 브로커, 컨트롤러

| 용어 | 뜻 | 우리 구성에서 |
|------|----|---------------|
| 노드(node) | Kafka 프로세스 하나. `node.id` 로 구분 | `KAFKA_NODE_ID: 1` 하나뿐 |
| 브로커(broker) | 클라이언트(producer/consumer)의 요청을 받고, 파티션 데이터를 디스크에 저장하는 역할 | 노드 1이 맡음 |
| 컨트롤러(controller) | 클러스터의 메타데이터(토픽 목록, 파티션 리더, 설정, 브로커 등록)를 관리하는 역할 | 노드 1이 같이 맡음 |
| combined 모드 | 한 프로세스가 broker 와 controller 를 같이 하는 것 | `KAFKA_PROCESS_ROLES: broker,controller` |

인프라에 비유하면, 컨트롤러는 "클러스터 설정과 상태를 들고 있는 관리 노드(etcd 같은 것)", 브로커는 "실제 데이터를 저장하고 서비스하는 데이터 노드"다.
운영에서는 둘을 분리하는 것이 권장이고, combined 모드는 개발·테스트용이다.

### 2.2 KRaft — ZooKeeper 가 없는 이유

Kafka 3.x 까지는 메타데이터를 외부 ZooKeeper 클러스터에 저장했다. Kafka 4.0 부터 ZooKeeper 모드가 제거되고 **KRaft**(Kafka + Raft 합의 알고리즘)만 남았다.
그래서 compose 에 ZooKeeper 컨테이너가 없다.

- 컨트롤러들이 Raft 로 리더를 뽑고, 메타데이터 변경을 **`__cluster_metadata` 라는 내부 로그**에 순서대로 기록한다. 토픽을 만들면 "토픽 생성 레코드"가 이 로그에 한 줄 붙는 식이다.
- 투표에 참여하는 컨트롤러 목록이 `controller.quorum.voters` 다. 우리는 `1@kafka:9093` (node 1, 주소 kafka:9093) 한 명이라 혼자 투표하고 혼자 리더가 된다.
- 과반수가 살아 있어야 쓰기가 되므로 운영에서는 3대(1대 장애 허용)나 5대(2대 장애 허용)로 둔다.

실제 쿼럼 상태:

```text
$ kafka-metadata-quorum.sh --bootstrap-server localhost:9092 describe --status
ClusterId:              5L6g3nShT-eMCtK--X86sw
LeaderId:               1
LeaderEpoch:            1
HighWatermark:          164
CurrentVoters:          [{"id": 1, "endpoints": ["CONTROLLER://kafka:9093"]}]
CurrentObservers:       []
```

`ClusterId` 는 compose 에 안 적었는데도 값이 있다. 이미지의 `/etc/kafka/docker/configureDefaults` 가 `CLUSTER_ID` 가 비어 있으면 고정값 `5L6g3nShT-eMCtK--X86sw` 를 넣기 때문이다(3장).
KRaft 는 시작 전에 저장소를 이 클러스터 ID 로 **포맷**해야 하는데(`kafka-storage.sh format`), 이미지가 그것까지 자동으로 해 준다.

### 2.3 토픽, 파티션, 오프셋, 세그먼트

```
topic: access-logs
└── partition 0  (리더: broker 1, 복제본: [1], ISR: [1])
     offset  0      1      2      3      4
           [msg]  [msg]  [msg]  [msg]  [msg]  ← 새 메시지는 항상 끝에 붙는다
     디스크: /tmp/kafka-logs/access-logs-0/00000000000000000000.log  (세그먼트 파일)
```

| 용어 | 뜻 |
|------|----|
| 토픽 | 메시지를 담는 이름 붙은 채널. DB의 테이블 이름 정도로 생각하면 된다 |
| 파티션 | 토픽을 쪼갠 단위. **순서는 파티션 안에서만 보장**된다. 병렬 처리 단위이기도 하다(컨슈머 하나가 파티션 하나를 맡음) |
| 오프셋 | 파티션 안 메시지의 일련번호(0부터). 메시지를 읽어도 지워지지 않고, 컨슈머가 "어디까지 읽었나"를 오프셋으로 기억한다 |
| 세그먼트 | 파티션 로그를 나눠 담는 실제 파일. 기본 1GB(`log.segment.bytes`)마다 새 파일. 보존 기간(기본 168시간=7일)이 지나면 세그먼트 단위로 삭제 |
| 복제(replication) | 파티션을 여러 브로커에 복사. 리더가 읽기·쓰기를 받고 팔로워가 따라 쓴다 |
| ISR | In-Sync Replicas. 리더를 잘 따라오고 있는 복제본 목록. `acks=all` 은 ISR 모두가 받아야 성공 |

실제 토픽 상태:

```text
$ kafka-topics.sh --bootstrap-server localhost:9092 --describe --topic access-logs
Topic: access-logs  TopicId: ROcJ_SIgQWGineuq0gNQvQ  PartitionCount: 1  ReplicationFactor: 1  Configs: min.insync.replicas=1
    Topic: access-logs  Partition: 0  Leader: 1  Replicas: 1  Isr: 1  Elr:   LastKnownElr:
```

파티션이 1개라서 지금은 **전체 순서가 보장**되지만, 컨슈머를 여러 개 띄워도 그중 1개만 일한다. 나중에 처리량을 늘리려면 파티션 수를 늘린다(줄일 수는 없다).

### 2.4 Producer, Consumer, 컨슈머 그룹

- **Producer** 는 `bootstrap.servers` 로 브로커에 붙어 메타데이터(어느 파티션의 리더가 누구인지)를 받고, 그 리더에게 메시지를 보낸다. 키가 있으면 키의 해시로 파티션을 고르고, 없으면 배치 단위로 골고루 나눈다(sticky partitioner).
- **Consumer** 는 `group.id` 를 가진 **컨슈머 그룹**에 속한다. 그룹 안에서 파티션을 나눠 맡고, 읽은 위치(오프셋)를 내부 토픽 **`__consumer_offsets`** 에 커밋한다.
  - 같은 그룹이면 메시지를 나눠 먹는다(작업 분산). 다른 그룹이면 각자 처음부터 전부 받는다(브로드캐스트).
  - `__consumer_offsets` 는 기본 50개 파티션이라, 컨슈머 그룹을 처음 쓰는 순간 `/tmp/kafka-logs/__consumer_offsets-0..49` 디렉터리가 생긴다.

실제로 `study-group` 으로 5개 중 3개만 읽고 그룹 상태를 본 결과:

```text
$ kafka-consumer-groups.sh --bootstrap-server localhost:9092 --describe --group study-group
GROUP        TOPIC        PARTITION  CURRENT-OFFSET  LOG-END-OFFSET  LAG
study-group  access-logs  0          3               5               2
```

- `CURRENT-OFFSET 3` : 이 그룹이 다음에 읽을 위치(0,1,2 를 읽음)
- `LOG-END-OFFSET 5` : 파티션 끝(다음 메시지가 들어갈 자리)
- `LAG 2` : 아직 안 읽은 메시지 수. **컨슈머 랙(lag)은 운영 모니터링 1순위 지표**다(12주차 메트릭과 연결됨).

### 2.5 리스너 세 개

| 이름 | 바인드(`listeners`) | 알려 주는 주소(`advertised.listeners`) | 누가 쓰나 |
|------|---------------------|----------------------------------------|-----------|
| `PLAINTEXT_HOST` | `:9092` | `localhost:9092` | 호스트(Mac)의 producer.py / consumer.py. compose `ports: 9092:9092` 로 열림 |
| `PLAINTEXT` | `:19092` | `kafka:19092` | 같은 Compose 네트워크의 컨테이너(`kafka-init` 등). 브로커끼리 통신(`inter.broker.listener.name`)도 이것 |
| `CONTROLLER` | `:9093` | (광고 안 함) | KRaft 컨트롤러 투표·메타데이터 복제. `controller.listener.names` |

왜 `listeners` 와 `advertised.listeners` 가 따로 있나:

```
1) 클라이언트 → bootstrap.servers(localhost:9092) 로 첫 접속
2) 브로커 → "파티션 0 리더는 node 1, 주소는 <advertised 주소>야" 라고 메타데이터 응답
3) 클라이언트 → 그 advertised 주소로 다시 접속해서 실제 produce/fetch
```

2)에서 받은 주소가 클라이언트 입장에서 닿지 않으면 첫 접속은 되는데 그 뒤에 멈춘다(가장 흔한 Kafka-on-Docker 실수).
호스트에서는 `localhost:9092`, 컨테이너에서는 `kafka:19092` 가 닿는 주소라서 리스너를 둘로 나눴다.
`listener.security.protocol.map` 은 "리스너 이름 → 보안 프로토콜" 표다. 세 개 모두 `PLAINTEXT`(암호화·인증 없음)이다. 운영이면 `SASL_SSL` 등을 쓴다.

---

## 3. 컨테이너가 뜨는 순서 (환경변수가 properties 가 되기까지)

compose 에는 `server.properties` 를 하나도 적지 않았다. 환경변수만 줬다. 이 이미지는 시작할 때 다음 순서로 설정 파일을 **만들어 낸다**.

```
ENTRYPOINT /__cacert_entrypoint.sh  →  CMD /etc/kafka/docker/run
  run
   ├─ configureDefaults   CLUSTER_ID 가 비어 있으면 5L6g3nShT-eMCtK--X86sw 로 채움
   ├─ configure           KRaft 확인(CLUSTER_ID 필수), SSL/SASL 변수 검사
   └─ launch
       ├─ kafka-run-class.sh kafka.docker.KafkaDockerWrapper setup
       │     --default-configs-dir /etc/kafka/docker      (이미지 기본값)
       │     --mounted-configs-dir /mnt/shared/config     (사용자가 마운트한 파일, 우리는 없음)
       │     --final-configs-dir   /opt/kafka/config      (최종 결과가 여기 생김)
       │   → KAFKA_* 환경변수를 property 로 바꿔 /opt/kafka/config/server.properties 작성
       │   → kafka-storage.sh format 과 같은 저장소 포맷(meta.properties 생성)
       └─ exec kafka-server-start.sh /opt/kafka/config/server.properties
             → kafka-run-class.sh kafka.Kafka ...  (java -Xmx1G -Xms1G ...)
```

### 3.1 환경변수 → property 이름 규칙

`KAFKA_` 를 떼고, 소문자로 바꾸고, `_` 를 `.` 으로 바꾼다.

| 원래 property 에 있는 문자 | 환경변수에서 쓰는 표기 | 예 |
|---------------------------|----------------------|----|
| `.` | `_` | `node.id` → `KAFKA_NODE_ID` |
| `_` | `__` (두 개) | `listener.name.x_y` 같은 경우 |
| `-` | `___` (세 개) | |

### 3.2 실제로 만들어진 `/opt/kafka/config/server.properties`

컨테이너 안에서 `cat` 한 결과 그대로다(576바이트, 컨테이너 시작 시각에 생성됨).

```properties
advertised.listeners=PLAINTEXT://kafka:19092,PLAINTEXT_HOST://localhost:9092
listeners=PLAINTEXT://:19092,CONTROLLER://:9093,PLAINTEXT_HOST://:9092
transaction.state.log.min.isr=1
controller.quorum.voters=1@kafka:9093
transaction.state.log.replication.factor=1
listener.security.protocol.map=CONTROLLER:PLAINTEXT,PLAINTEXT:PLAINTEXT,PLAINTEXT_HOST:PLAINTEXT
inter.broker.listener.name=PLAINTEXT
controller.listener.names=CONTROLLER
offsets.topic.replication.factor=1
node.id=1
auto.create.topics.enable=false
group.initial.rebalance.delay.ms=0
process.roles=broker,controller
```

compose 의 환경변수 13개가 13줄로 그대로 옮겨졌다. **이미지 기본값(`/etc/kafka/docker/server.properties`)은 합쳐지지 않았다.**
`KAFKA_*` 환경변수를 하나라도 주면 래퍼가 기본 파일을 쓰지 않고 환경변수만으로 파일을 만든다. 적지 않은 설정은 Kafka 자체 기본값(코드에 박힌 값)이 쓰인다.

이 차이 때문에 생기는 중요한 결과가 다음 절의 로그 디렉터리다.

### 3.3 `log.dirs` 를 안 줬더니 `/tmp/kafka-logs`

| 어디 | `log.dirs` 값 |
|------|--------------|
| 이미지 기본 파일 `/etc/kafka/docker/server.properties` | `/tmp/kraft-combined-logs` (환경변수를 주면 안 쓰임) |
| 이미지가 선언한 VOLUME | `/var/lib/kafka/data` (선언만 있고, 설정이 가리키지 않아 비어 있음) |
| **실제 적용값** | `log.dirs=null` → Kafka 코드 기본값 `log.dir=/tmp/kafka-logs` |

`kafka-configs.sh --describe --all` 로 확인한 값:

```text
log.dir=/tmp/kafka-logs   synonyms={DEFAULT_CONFIG:log.dir=/tmp/kafka-logs}
log.dirs=null             synonyms={}
```

`/tmp/kafka-logs` 는 볼륨이 아니라 **컨테이너의 쓰기 레이어**다. 직접 확인한 동작:

| 동작 | 메시지 5개를 넣은 뒤 `kafka-get-offsets.sh` 결과 |
|------|----------------------------------------------|
| `docker restart ai_log_analyzer_kafka` | `access-logs:0:5` — 그대로 남음 |
| `docker compose down` → `up -d kafka kafka-init` | `access-logs:0:0` — 메시지와 컨슈머 그룹이 모두 사라짐(토픽은 kafka-init 이 다시 만듦) |

학습 단계에서는 오히려 편하다(`down` 하면 깨끗한 상태). 데이터를 남기고 싶어지면 compose 에 다음 두 가지를 더하면 된다. 지금은 적용하지 않았다.

```yaml
# kafka.environment 에 추가
KAFKA_LOG_DIRS: /var/lib/kafka/data
# kafka 에 추가
volumes:
  - kafka-data:/var/lib/kafka/data
# 파일 맨 아래
volumes:
  kafka-data:
```

---

## 4. `/opt/kafka/config` 파일들

```
/opt/kafka/config/
├── server.properties            ★ 실제로 쓰이는 브로커 설정 (시작할 때 생성, 3.2절)
├── log4j2.yaml                  ★ 브로커 로그 설정 (시작할 때 /etc/kafka/docker 에서 복사)
├── tools-log4j2.yaml            ★ bin/*.sh 도구들의 로그 설정 (시작할 때 복사)
├── broker.properties            예제: broker 전용 노드 (node.id=2)
├── controller.properties        예제: controller 전용 노드 (node.id=1)
├── producer.properties          예제: kafka-console-producer 등에 --producer.config 로 넘기는 클라이언트 설정
├── consumer.properties          예제: 컨슈머 클라이언트 설정
├── connect-*.properties         Kafka Connect(외부 시스템 연동) 예제
├── connect-log4j2.yaml          Kafka Connect 로그 설정
└── trogdor.conf                 Trogdor(장애 주입/부하 테스트 프레임워크) 예제
```

★ 세 개만 지금 브로커가 실제로 읽는다. 나머지는 배포판에 들어 있는 **예제·템플릿**이다. 그래도 각 설정의 의미를 공부하기에는 좋은 자료다.

### 4.1 compose 환경변수 ↔ property 매핑 (우리가 준 13개)

| compose 환경변수 | property | 우리 값 | 뜻 | 안 줬을 때 |
|------------------|----------|---------|----|------------|
| `KAFKA_NODE_ID` | `node.id` | `1` | 클러스터 안에서 이 노드의 번호 | 필수 |
| `KAFKA_PROCESS_ROLES` | `process.roles` | `broker,controller` | 이 노드의 역할. KRaft 모드 표시이기도 함 | 필수 |
| `KAFKA_LISTENERS` | `listeners` | `PLAINTEXT://:19092,CONTROLLER://:9093,PLAINTEXT_HOST://:9092` | 실제로 소켓을 여는 주소(바인드). 호스트 비우면 모든 인터페이스 | 이미지가 advertised 에서 유도 |
| `KAFKA_ADVERTISED_LISTENERS` | `advertised.listeners` | `PLAINTEXT://kafka:19092,PLAINTEXT_HOST://localhost:9092` | 클라이언트에게 "이 주소로 다시 붙어라"고 알려 주는 주소 | `listeners` 와 같음 |
| `KAFKA_LISTENER_SECURITY_PROTOCOL_MAP` | `listener.security.protocol.map` | 세 리스너 모두 `PLAINTEXT` | 리스너 이름 → 보안 프로토콜 | 이름이 표준(PLAINTEXT 등)이 아니면 필수 |
| `KAFKA_CONTROLLER_LISTENER_NAMES` | `controller.listener.names` | `CONTROLLER` | 컨트롤러 통신에 쓸 리스너 이름 | KRaft 에서 필수 |
| `KAFKA_CONTROLLER_QUORUM_VOTERS` | `controller.quorum.voters` | `1@kafka:9093` | KRaft 투표자 목록 `id@host:port` (정적 쿼럼) | 대신 `controller.quorum.bootstrap.servers`(동적 쿼럼) |
| `KAFKA_INTER_BROKER_LISTENER_NAME` | `inter.broker.listener.name` | `PLAINTEXT` | 브로커끼리 복제할 때 쓰는 리스너 | `PLAINTEXT` |
| `KAFKA_OFFSETS_TOPIC_REPLICATION_FACTOR` | `offsets.topic.replication.factor` | `1` | `__consumer_offsets` 복제 수 | `3` → 브로커 1대면 그룹 기능이 실패 |
| `KAFKA_TRANSACTION_STATE_LOG_REPLICATION_FACTOR` | `transaction.state.log.replication.factor` | `1` | 트랜잭션 상태 토픽 복제 수 | `3` |
| `KAFKA_TRANSACTION_STATE_LOG_MIN_ISR` | `transaction.state.log.min.isr` | `1` | 그 토픽의 최소 ISR | `2` |
| `KAFKA_GROUP_INITIAL_REBALANCE_DELAY_MS` | `group.initial.rebalance.delay.ms` | `0` | 첫 컨슈머가 들어왔을 때 다른 멤버를 기다리는 시간 | `3000` (실습 때 3초 멈춤이 사라짐) |
| `KAFKA_AUTO_CREATE_TOPICS_ENABLE` | `auto.create.topics.enable` | `false` | 없는 토픽에 쓰면 자동 생성할지 | `true` (오타 토픽이 몰래 생기는 것을 막으려고 끔) |

`kafka-configs.sh --describe --all` 의 `synonyms` 를 보면 값의 출처를 알 수 있다.
`STATIC_BROKER_CONFIG` 는 server.properties 에서 온 값, `DEFAULT_CONFIG` 는 Kafka 코드 기본값, `DYNAMIC_*` 는 실행 중에 `kafka-configs.sh --alter` 로 바꾼 값이다.

```text
auto.create.topics.enable=false  synonyms={STATIC_BROKER_CONFIG:auto.create.topics.enable=false, DEFAULT_CONFIG:auto.create.topics.enable=true}
```

### 4.2 안 줬지만 알아 둘 기본값 (실제 적용값)

| property | 값 | 뜻 |
|----------|----|----|
| `log.dir` / `log.dirs` | `/tmp/kafka-logs` / `null` | 데이터 디렉터리(3.3절) |
| `num.partitions` | `1` | 파티션 수를 안 주고 토픽을 만들 때 기본값 |
| `default.replication.factor` | `1` | 복제 수 기본값 |
| `min.insync.replicas` | `1` | `acks=all` 일 때 최소 몇 개 복제본이 받아야 성공인지 |
| `log.retention.hours` | `168` | 7일 지난 세그먼트 삭제 |
| `log.retention.bytes` | `-1` | 크기 제한 없음 |
| `log.segment.bytes` | `1073741824` | 세그먼트 파일 1GB 마다 새 파일 |
| `log.cleanup.policy` | `delete` | 오래된 데이터 처리 방식(`compact` 는 키별 최신값만 유지) |
| `message.max.bytes` | `1048588` | 메시지(배치) 최대 약 1MB |
| `num.network.threads` / `num.io.threads` | `3` / `8` | 요청 수신 스레드 / 디스크 처리 스레드 |
| `offsets.topic.num.partitions` | `50` | `__consumer_offsets` 파티션 수 |
| `delete.topic.enable` | `true` | 토픽 삭제 허용 |
| JVM 힙 | `-Xmx1G -Xms1G` | `kafka-server-start.sh` 기본값. `KAFKA_HEAP_OPTS` 로 변경 |

### 4.3 broker.properties / controller.properties — 분리 배포 예제

combined 모드를 둘로 나누면 이렇게 된다는 예제다. 차이만 보면:

| | `controller.properties` | `broker.properties` |
|--|------------------------|---------------------|
| `process.roles` | `controller` | `broker` |
| `node.id` | `1` | `2` |
| `listeners` | `CONTROLLER://:9093` | `PLAINTEXT://localhost:9092` |
| 컨트롤러 찾기 | `controller.quorum.bootstrap.servers=localhost:9093` | 같음 |
| `log.dirs` | `/tmp/kraft-controller-logs` | `/tmp/kraft-broker-logs` |

여기는 `controller.quorum.voters`(정적, 우리 구성) 대신 `controller.quorum.bootstrap.servers`(동적 쿼럼, KIP-853)를 쓴다.
동적 쿼럼은 컨트롤러를 나중에 `kafka-metadata-quorum.sh add-controller` 로 늘리거나 줄일 수 있다. 13주차 쿠버네티스 단계에서 다시 볼 만한 차이다.

### 4.4 producer.properties / consumer.properties — 클라이언트 설정 예제

브로커는 이 파일을 읽지 않는다. 콘솔 도구에 `--command-config` 나 `--producer.config`/`--consumer.config` 로 넘기거나, producer.py / consumer.py 에서 같은 이름의 설정을 고를 때 참고하는 자료다.
(`confluent-kafka` 는 librdkafka 기반이라 이름 대부분이 같지만 일부 기본값이 다르다. 코드에서 쓸 때는 librdkafka 문서를 기준으로 본다.)

producer.properties 의 핵심:

| 설정 | 예제 값 | 뜻 |
|------|---------|----|
| `bootstrap.servers` | `localhost:9092` | 처음 붙을 브로커 |
| `acks` | `all` | ISR 모두 저장해야 성공. `1` 은 리더만, `0` 은 확인 안 함 |
| `enable.idempotence` | `true` | 재시도해도 중복 저장 안 되게(프로듀서 ID + 시퀀스 번호) |
| `retries` / `delivery.timeout.ms` | 최대 / `120000` | 2분 안에서 계속 재시도 |
| `linger.ms` / `batch.size` | `5` / `16384` | 5ms 모으거나 16KB 차면 한 배치로 전송. 처리량 vs 지연의 손잡이 |
| `compression.type` | `none` | `lz4`, `zstd` 등으로 네트워크·디스크 절약 |
| `key.serializer` / `value.serializer` | String | 메시지를 바이트로 바꾸는 방법 |

실습 중 `kafka-dump-log.sh` 출력에 `producerId: 0 ... sequence: 0..4` 가 찍혔는데, 이것이 idempotence 의 흔적이다(콘솔 프로듀서도 기본으로 켬).

consumer.properties 의 핵심:

| 설정 | 예제 값 | 뜻 |
|------|---------|----|
| `group.id` | `test-consumer-group` | 컨슈머 그룹 이름. 오프셋 커밋의 주인 |
| `auto.offset.reset` | `earliest` | 커밋된 오프셋이 없을 때 처음부터(`earliest`) 또는 끝부터(`latest`, Kafka 기본) |
| `enable.auto.commit` / `auto.commit.interval.ms` | `true` / `5000` | 5초마다 자동 커밋. 처리 전에 커밋되면 장애 시 유실 가능 → ETL 에서는 처리 후 수동 커밋을 많이 쓴다 |
| `isolation.level` | `read_uncommitted` | 트랜잭션 미완료 메시지도 읽음 |
| `partition.assignment.strategy` | `CooperativeStickyAssignor` | 리밸런스 때 파티션을 덜 흔드는 할당 방식 |
| `session.timeout.ms` / `heartbeat.interval.ms` | `30000` / `10000` | 하트비트가 30초 끊기면 그룹에서 제외 |
| `max.poll.interval.ms` / `max.poll.records` | `300000` / `500` | poll 사이 5분 넘게 처리하면 죽은 것으로 판단 / 한 번에 최대 500건 |

---

## 5. 로그 디렉터리 `/tmp/kafka-logs`

메시지 5개를 넣고 컨슈머 그룹을 한 번 쓴 뒤의 실제 모습:

```text
/tmp/kafka-logs/
├── .lock                             다른 프로세스가 같은 디렉터리를 못 쓰게 잠금
├── meta.properties                   cluster.id=5L6g3nShT-eMCtK--X86sw, node.id=1, directory.id=...
├── recovery-point-offset-checkpoint  어디까지 디스크에 확실히 flush 됐나 (재시작 복구용)
├── replication-offset-checkpoint     파티션별 high watermark
├── log-start-offset-checkpoint       보존 정책으로 지워진 뒤의 시작 오프셋
├── cleaner-offset-checkpoint         compaction 진행 위치
├── __cluster_metadata-0/             KRaft 메타데이터 로그 (컨트롤러 역할의 데이터)
│   ├── 00000000000000000000.log
│   ├── 00000000000000000000-0000000000.checkpoint   메타데이터 스냅샷
│   └── quorum-state                  현재 리더, epoch, 투표 정보
├── access-logs-0/                    토픽-파티션 = 디렉터리 하나
│   ├── 00000000000000000000.log        메시지 본문 (파일 이름 = 시작 오프셋)
│   ├── 00000000000000000000.index      오프셋 → 파일 위치 (sparse index)
│   ├── 00000000000000000000.timeindex  타임스탬프 → 오프셋
│   ├── leader-epoch-checkpoint
│   └── partition.metadata              topic_id
└── __consumer_offsets-0 … -49/       컨슈머 그룹 오프셋 저장소 (그룹을 처음 쓸 때 생김)
```

세그먼트 안을 직접 열어 보면 오프셋마다 메시지가 한 줄씩 들어 있다.

```text
$ kafka-dump-log.sh --files /tmp/kafka-logs/access-logs-0/00000000000000000000.log --print-data-log
baseOffset: 0 lastOffset: 4 count: 5 ... producerId: 0 producerEpoch: 0 ... isTransactional: false
| offset: 0 CreateTime: ... keySize: -1 valueSize: 78 sequence: 0 payload: 127.0.0.1 - - [16/Aug/2026:09:00:00 +0900] "GET /index.html HTTP/1.1" 200 2326
| offset: 1 CreateTime: ... keySize: -1 valueSize: 80 sequence: 1 payload: 192.168.1.10 - - [16/Aug/2026:09:03:07 +0900] "GET /about.html HTTP/1.1" 200 512
| offset: 2 CreateTime: ... keySize: -1 valueSize: 76 sequence: 2 payload: 192.168.1.24 - - [16/Aug/2026:09:06:14 +0900] "GET /login HTTP/1.1" 200 1024
```

- 5개가 **배치 1개**(`baseOffset 0 ~ lastOffset 4`)로 저장됐다. 프로듀서가 모아서 보냈기 때문이다.
- `keySize: -1` 은 키 없이 보냈다는 뜻이다. 파티션이 1개라 지금은 상관없다.

`.index` 와 `.timeindex` 가 10MB 로 보이는 것은 미리 잡아 둔 크기(preallocate)라서다. 세그먼트가 닫히면 실제 크기로 줄어든다.

---

## 6. `/opt/kafka/bin` 스크립트

### 6.1 구조: 거의 모든 스크립트는 한 줄짜리 래퍼

```bash
$ cat /opt/kafka/bin/kafka-topics.sh   # (라이선스 주석 제외)
exec $(dirname $0)/kafka-run-class.sh org.apache.kafka.tools.TopicCommand "$@"
```

- `kafka-run-class.sh` 가 `libs/` 의 jar 110개를 클래스패스로 묶고, JVM 옵션·로그 설정(`config/tools-log4j2.yaml`)을 붙여 `java <클래스> <인자>` 를 실행한다.
- 즉 `kafka-*.sh` 는 전부 **Java 프로그램을 부르는 입구**다. 호스트에 Kafka 를 설치하지 않고 `docker exec` 로 컨테이너 안 스크립트를 쓰는 이유다.
- `windows/` 에는 같은 역할의 `.bat` 파일이 있다.
- 브로커 자체도 `kafka-server-start.sh server.properties` → `kafka-run-class.sh kafka.Kafka` 로 뜬 Java 프로세스다(`ps` 로 보면 `java -Xmx1G -Xms1G ... kafka.Kafka /opt/kafka/config/server.properties`).

### 6.2 용도별 정리

★ = 9주차에 바로 쓰는 것

**서버 실행·저장소**

| 스크립트 | 용도 |
|----------|------|
| `kafka-server-start.sh` | 브로커/컨트롤러 시작. 이미지의 `launch` 가 마지막에 이걸 `exec` 한다 |
| `kafka-server-stop.sh` | 프로세스를 찾아 종료 (컨테이너에선 `docker stop` 이 대신함) |
| `kafka-storage.sh` | `random-uuid`(클러스터 ID 생성), `format`(로그 디렉터리 포맷), `info`. 이미지가 자동으로 format 함 |
| `kafka-run-class.sh` | 모든 스크립트의 공통 실행기 |

**토픽·데이터** ★

| 스크립트 | 용도 |
|----------|------|
| ★ `kafka-topics.sh` | 토픽 생성·목록·상세·파티션 증설·삭제. `kafka-init` 이 쓰는 것 |
| ★ `kafka-console-producer.sh` | 표준입력 한 줄 = 메시지 하나로 보냄 |
| ★ `kafka-console-consumer.sh` | 메시지를 표준출력으로. `--from-beginning`, `--group`, `--max-messages` |
| ★ `kafka-get-offsets.sh` | 파티션별 끝 오프셋(또는 시각 기준 오프셋) |
| `kafka-delete-records.sh` | 특정 오프셋 이전 메시지를 지움(log start offset 이동) |
| `kafka-dump-log.sh` | 세그먼트 파일(`.log`, `.index`, 메타데이터 로그)을 직접 해석. 공부용으로 최고 |

**컨슈머 그룹** ★

| 스크립트 | 용도 |
|----------|------|
| ★ `kafka-consumer-groups.sh` | 그룹 목록·상세(오프셋, LAG)·오프셋 리셋(`--reset-offsets`)·삭제 |
| `kafka-groups.sh` | 모든 종류의 그룹(classic/consumer/share/streams) 목록 |
| `kafka-share-groups.sh`, `kafka-console-share-consumer.sh` | Share group(큐처럼 메시지를 나눠 받는 새 그룹 유형, KIP-932) |
| `kafka-streams-groups.sh`, `kafka-streams-application-reset.sh` | Kafka Streams 앱용 |

**설정·클러스터 상태**

| 스크립트 | 용도 |
|----------|------|
| ★ `kafka-broker-api-versions.sh` | 브로커에 붙어 지원 API 목록을 받음. 우리 healthcheck 가 이걸로 "붙을 수 있나"만 확인 |
| `kafka-configs.sh` | 브로커·토픽·클라이언트 설정 조회(`--describe --all`)와 실행 중 변경(`--alter`) |
| `kafka-metadata-quorum.sh` | KRaft 쿼럼 상태(`describe --status`, `--replication`), 컨트롤러 추가·제거 |
| `kafka-metadata-shell.sh` | 메타데이터 로그를 파일시스템처럼 탐색(`ls`, `cat`) |
| `kafka-cluster.sh` | 클러스터 ID 조회, 브로커 등록 해제 |
| `kafka-features.sh` | 기능 버전(metadata.version 등) 조회·업그레이드 |
| `kafka-log-dirs.sh` | 브로커별 로그 디렉터리와 파티션 크기 |
| `kafka-reassign-partitions.sh` | 파티션을 다른 브로커로 옮김(브로커 증설 시) |
| `kafka-leader-election.sh` | 파티션 리더 재선출 |
| `kafka-replica-verification.sh` | 복제본 데이터 일치 확인 |
| `kafka-acls.sh`, `kafka-delegation-tokens.sh` | 권한(ACL), 위임 토큰. 보안 설정 시 |
| `kafka-client-metrics.sh` | 클라이언트 메트릭 수집 구독 설정 (KIP-714) |
| `kafka-transactions.sh` | 진행 중 트랜잭션 조회·중단 |
| `kafka-jmx.sh` | JMX 메트릭 조회 도구 |

**성능·검증 테스트**

| 스크립트 | 용도 |
|----------|------|
| `kafka-producer-perf-test.sh` / `kafka-consumer-perf-test.sh` | 처리량(msg/s, MB/s)·지연 측정 |
| `kafka-share-consumer-perf-test.sh` | share consumer 성능 측정 |
| `kafka-e2e-latency.sh` | produce → consume 왕복 지연 |
| `kafka-verifiable-producer.sh` / `-consumer.sh` / `-share-consumer.sh` | 시스템 테스트용 검증 클라이언트 |
| `trogdor.sh` | 장애 주입·부하 테스트 프레임워크 |

**Kafka Connect** (외부 시스템 ↔ Kafka 를 코드 없이 잇는 프레임워크)

| 스크립트 | 용도 |
|----------|------|
| `connect-standalone.sh` / `connect-distributed.sh` | Connect 워커 실행(단독/분산) |
| `connect-mirror-maker.sh` | 클러스터 간 토픽 복제(MirrorMaker 2) |
| `connect-plugin-path.sh`, `connect-internal-topics.sh` | 플러그인 경로 점검, Connect 내부 토픽 관리 |

---

## 7. 실습 순서

루트(`log-analyzer/`)에서 그대로 친다. 결과 예시는 2026-12-04 실제 출력이다.

```bash
F=docker/docker-compose.yml
K=ai_log_analyzer_kafka
B=/opt/kafka/bin

# 0) 띄우기 (web-api 는 빼고 Kafka 만)
docker compose -f $F up -d kafka kafka-init
docker compose -f $F ps -a          # kafka: Up (healthy), kafka-init: Exited (0)

# 1) 이미지가 만든 설정 파일 보기 (3.2절)
docker exec $K cat /opt/kafka/config/server.properties
docker exec $K cat /etc/kafka/docker/server.properties   # 이미지 기본값 (쓰이지 않음)

# 2) 클러스터·쿼럼 확인 (2.2절)
docker exec $K $B/kafka-metadata-quorum.sh --bootstrap-server localhost:9092 describe --status
docker exec $K $B/kafka-cluster.sh cluster-id --bootstrap-server localhost:9092

# 3) 토픽 보기 (2.3절)
docker exec $K $B/kafka-topics.sh --bootstrap-server localhost:9092 --list
docker exec $K $B/kafka-topics.sh --bootstrap-server localhost:9092 --describe --topic access-logs

# 4) 메시지 5개 넣기 (컨테이너용 리스너 kafka:19092 로 넣어 봄)
head -5 tests/fixtures/test_access.log | \
  docker exec -i $K $B/kafka-console-producer.sh --bootstrap-server kafka:19092 --topic access-logs
docker exec $K $B/kafka-get-offsets.sh --bootstrap-server localhost:9092 --topic access-logs
#   access-logs:0:5

# 5) 그룹으로 3개만 읽고 LAG 확인 (2.4절)
docker exec $K $B/kafka-console-consumer.sh --bootstrap-server localhost:9092 \
  --topic access-logs --group study-group --from-beginning --max-messages 3 --timeout-ms 10000 \
  --formatter-property print.offset=true --formatter-property print.partition=true
#   Partition:0  Offset:0  127.0.0.1 - - [16/Aug/2026:09:00:00 +0900] "GET /index.html ...
docker exec $K $B/kafka-consumer-groups.sh --bootstrap-server localhost:9092 --describe --group study-group
#   CURRENT-OFFSET 3   LOG-END-OFFSET 5   LAG 2

# 6) 같은 그룹으로 다시 읽으면 3번부터 나온다 (오프셋을 기억하니까)
docker exec $K $B/kafka-console-consumer.sh --bootstrap-server localhost:9092 \
  --topic access-logs --group study-group --max-messages 2 --timeout-ms 10000

# 7) 그룹 오프셋을 처음으로 되감기 (재처리 실습. 그룹에 붙은 컨슈머가 없어야 함)
docker exec $K $B/kafka-consumer-groups.sh --bootstrap-server localhost:9092 \
  --group study-group --topic access-logs --reset-offsets --to-earliest --execute

# 8) 디스크 들여다보기 (5장)
docker exec $K ls -la /tmp/kafka-logs /tmp/kafka-logs/access-logs-0
docker exec $K cat /tmp/kafka-logs/meta.properties
docker exec $K $B/kafka-dump-log.sh --print-data-log \
  --files /tmp/kafka-logs/access-logs-0/00000000000000000000.log

# 9) 설정의 출처 보기 (4.1절)
docker exec $K $B/kafka-configs.sh --bootstrap-server localhost:9092 \
  --entity-type brokers --entity-name 1 --describe --all | grep -E "log.dir|num.partitions|auto.create"
docker exec $K $B/kafka-configs.sh --bootstrap-server localhost:9092 \
  --entity-type topics --entity-name access-logs --describe --all | grep retention

# 10) 데이터 수명 확인 (3.3절)
docker restart $K && sleep 15
docker exec $K $B/kafka-get-offsets.sh --bootstrap-server localhost:9092 --topic access-logs   # 5 그대로
docker compose -f $F down && docker compose -f $F up -d kafka kafka-init && sleep 25
docker exec $K $B/kafka-get-offsets.sh --bootstrap-server localhost:9092 --topic access-logs   # 0 으로 초기화
```

6)에서는 offset 3, 4 의 두 줄(`10.0.0.5 - frank ...`, `10.0.0.18 - alice ...`)이 나온다. 7)의 결과는 `NEW-OFFSET 0` 이다.

4.4.0 의 콘솔 컨슈머는 실행할 때마다 두 가지 안내를 찍는다. 에러가 아니다.
- `--property` 는 deprecated 이니 `--formatter-property` 를 쓰라는 경고(위 예시는 새 옵션으로 적었다).
- `The consumer rebalance protocol (KIP-848) is production-ready!` — 새 그룹 프로토콜(`group.protocol=consumer`)이 있다는 안내. 지금은 기존 `classic` 프로토콜로 돈다.

---

## 8. 정리 퀴즈

답은 각 질문 아래 접어 두었다.

1. 이 구성에 ZooKeeper 가 없는 이유는?
   <details><summary>답</summary>Kafka 4.0 부터 ZooKeeper 모드가 제거되고 KRaft 만 남았다. 컨트롤러가 메타데이터를 <code>__cluster_metadata</code> 로그에 Raft 로 기록한다.</details>
2. 호스트의 producer.py 는 `localhost:9092`, kafka-init 은 `kafka:19092` 를 쓰는 이유는?
   <details><summary>답</summary>클라이언트는 첫 접속 뒤 advertised listener 주소로 다시 붙는다. 컨테이너 안의 localhost 는 자기 자신이라, 호스트용과 컨테이너용 주소를 다른 리스너로 나눠 광고해야 한다.</details>
3. `offsets.topic.replication.factor` 를 1로 낮추지 않으면?
   <details><summary>답</summary>기본값 3인데 브로커가 1대라 <code>__consumer_offsets</code> 를 만들 수 없어 컨슈머 그룹(오프셋 커밋)이 동작하지 않는다.</details>
4. `docker compose down` 뒤 메시지가 사라지는 이유는?
   <details><summary>답</summary><code>log.dirs</code> 를 주지 않아 기본값 <code>/tmp/kafka-logs</code> 에 저장되고, 이곳은 볼륨이 아닌 컨테이너 쓰기 레이어라 컨테이너 삭제와 함께 지워진다.</details>
5. 같은 group.id 로 컨슈머 2개를 띄우면 지금 구성에서 무슨 일이 생기나?
   <details><summary>답</summary>파티션이 1개라 한 컨슈머만 파티션을 할당받고 다른 하나는 놀게 된다. 병렬 처리하려면 파티션을 늘려야 한다.</details>
6. LAG 이 계속 커지면 무엇을 의심하나?
   <details><summary>답</summary>컨슈머 처리 속도가 유입 속도를 못 따라감(처리 로직 병목, 컨슈머 다운, 리밸런스 반복). 파티션·컨슈머 증설이나 배치 처리로 대응한다.</details>

---

관련 문서: [kafka_compose_setup.md](kafka_compose_setup.md) (구성 이유와 첫 확인), [kafka_producer_guide.md](kafka_producer_guide.md) (2단계 producer 가이드)
