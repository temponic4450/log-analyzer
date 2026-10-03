# AI/MLOps 전환 12주 로드맵 (개정)

목표: 인프라/ETL 경험을 기반으로 AI Platform Engineer 또는 MLOps Engineer로 전환  
프로젝트: `log-analyzer`  
기준일: 2026-08-28  
변경 원칙: 원본 12주 골격을 유지한다. Kafka는 9주 초 3~4일(Compose). IaC·쿠버네티스는 11–12주에 개념+최소 구현만.

최종 포트폴리오: AI Log Analyzer → FastAPI → Docker → Kafka(수집, Compose) → Ollama → MLflow/CI → Kubernetes(kind) → Terraform(IaC) → Helm(차트 1개) → Monitoring

## 지금 위치

| 주차 | 상태 |
|------|------|
| 1–6주 | 완료 |
| 7–8주 | 진행 중 (Ollama 환경 구성까지) |
| 9–10주 | 예정 (Kafka 최소 → MLflow/CI) |
| 11–12주 | 예정 (kind + YAML → Terraform → Helm 차트 1개 → 관측/문서) |

---

## 1–2주 — Python / Git 기초 (완료)

원본: Python 기초, Git, uv, 가상환경, 함수/클래스, 예외처리, 파일입출력. Cursor로 코드 리뷰·리팩터링.

이 프로젝트에서 한 것:

- `src/parser.py`: 클래스, TypedDict, 정규식, logging, 한 줄 실패 시 `ValueError`
- 파일 입출력: `parse_file` → `parse_lines` → `parse_line`
- Cursor로 파서 구조 파악, 리팩터링 연습 (`docs/parser/parser_structure_guide.md`)

---

## 3–4주 — 프로젝트 v1: 로그 파서 + ETL (완료)

원본: Apache/Nginx 로그 파서. Pandas ETL, SQLite, GitHub.

이 프로젝트에서 한 것:

- Apache Common Log 파서 (`src/parser.py`)
- ETL (`src/etl.py`, `src/run.py`): Extract → Transform(DataFrame) → Load(SQLite)
- 샘플 로그 `src/test_access.log` → `src/logs.db` (`logs` 테이블)
- 컬럼: ip, ident, user, time, method, path, protocol, status, size

아직 안 해도 되는 것: Nginx 전용 파서, 대용량 스트리밍 파서.

---

## 5–6주 — FastAPI + Docker + pytest (완료)

원본: FastAPI REST API, Docker/Compose, pytest.

이 프로젝트에서 한 것:

- dummy API (`api/main.py`) → SQLite API (`api/log_db_to_api.py`)
- `GET /api/v1/logs`, `/logs/stats`, `/logs/stats-ip`
- `DB_PATH` 환경변수, Docker Compose 볼륨 (`api/`, `src/`)
- `api/test_api.py` 5개 테스트, 컨테이너에서 통과
- 학습 기록: `docs/fastapi/fastapi_guide.md`, `docs/20260822/worklog_20260822.md`

남은 작은 정리(필수는 아님): 연결 `with` 처리, `COUNT(*)` 전체 건수 분리.

---

## 7–8주 — Ollama + 로그 요약 / RAG (진행 중)

원본: Ollama + 소형 LLM, 로그 원인 요약, 간단한 RAG.

이미 한 것:

- Ollama 0.32.15, `gemma2:2b` 실행
- 사용 계획: `docs/ollama/ollama_setup_guide.md`

이번 주에 할 것 (Kafka는 넣지 않음):

1. FastAPI에서 Ollama `POST /api/chat` 호출 (`stream: false`)
2. `/logs/stats` 숫자 → 3~5문장 요약 엔드포인트
3. 4xx/5xx 샘플 10~20줄만 넣어 원인 설명
4. `format: json` 실패 시 원문 폴백
5. Docker API → 호스트 Ollama: `http://host.docker.internal:11434`
6. RAG는 벡터DB 없이, 최근 에러 로그 몇 줄을 프롬프트에 붙이는 수준

하지 말 것: LangChain 전체, 자체 임베딩 클러스터, 여러 모델 A/B.

---

## 9–10주 — Kafka(최소) + MLflow + CI + 모니터링 개념

원본: MLflow, GitHub Actions CI, 기본 모니터링.

### 9주 초 (3~4일) — Kafka만 이 자리에

배치 ETL을 버리지 않고, 파일 읽기 앞에 큐 하나만 둔다.

```
test_access.log → producer → topic `access-logs`
                              → consumer → 기존 LogParser + ETL → SQLite → FastAPI
```

할 것:

- Compose에 Kafka 1개 (KRaft, ZooKeeper 없음)
- topic 1개, partition 1개
- producer / consumer 스크립트 각 1개
- 기존 `LogParser`, `ETLModule` 재사용
- SQLite·FastAPI는 그대로

하지 말 것: Schema Registry, Kafka Streams, Flink, ksqlDB, **Kafka를 Kubernetes에 올리기(Strimzi)**.

### 9주 후반 ~ 10주 — 원본 그대로

- MLflow: 요약 프롬프트·모델(`gemma2:2b` 등) 실험을 몇 개만 기록
- GitHub Actions: pytest + Docker 이미지 빌드
- 모니터링 개념: API 헬스체크, 요청 수. Prometheus는 11–12주에 연결

---

## 11–12주 — Kubernetes + Terraform(IaC) + Helm + 관측 + 문서

원본: kind 배포, Prometheus/Grafana, README·아키텍처 문서.

이 2주의 목표: **Compose로 돌리던 FastAPI를 kind에 올리고, 그 상태를 Terraform으로 선언**한다.  
클라우드 클러스터는 만들지 않는다.

### 취업 공고에서 실제로 보이는 이름

MLOps / Platform 공고는 거의 같은 세트를 적는다: **Kubernetes + Helm + Terraform**, 그리고 Prometheus/Grafana.

- **Terraform**: IaC의 기본 언어. 공고에 OpenTofu라고 쓰는 곳은 드물다. CLI는 로컬 실습에 무료. HCL은 OpenTofu와 같아서, 나중에 OSS 바이너리가 필요하면 옮기기만 하면 된다.
- **Helm**: 공고에 나오는 건 “차트를 배포할 줄 안다”이다. 차트를 처음부터 작성하는 능력은 시니어 과제다.
- **kind**: EKS/GKE와 **같은 API**를 로컬에서 연습하는 도구. 클라우드 비용 없이 포트폴리오에 “k8s에 올려 봤다”를 남긴다.

### Helm을 넣으면 복잡해지나

차트를 **쓰는 것**과 **만드는 것**이 다르다.

| 하는 일 | 난이도 | 이 로드맵 |
|---------|--------|-----------|
| `helm install` + `values.yaml` 몇 줄 | Compose `up`과 비슷 | **한다** (Prometheus 차트 1개, 하루) |
| FastAPI용 차트를 직접 작성 | YAML 템플릿 + 테스트. 2주를 먹음 | 안 함. FastAPI는 YAML/Terraform |
| Terraform `helm_release`로 Operator(Strimzi) | Helm + Terraform + CRD가 한 번에 | 안 함 |

그래서 Helm은 빼지 않는다. 다만 **설치만** 한다.

### Gemini 제안과 이 문서의 차이

Gemini는 11–12주에 OpenTofu + Helm + **Strimzi Kafka**를 한 번에 넣자고 했다.

가져오는 것: IaC는 11–12주에만, 로컬 kind, `init → plan → apply`, Helm 개념.  
빼는 것: kind 위 Strimzi, apply 한 줄로 Kafka까지.

Kafka는 이미 9주 Compose에 있다. 11–12주는 **FastAPI를 kind에 올리는 연습**이다. IaC 도구는 공고에 맞게 **Terraform**을 쓴다.

### Compose ↔ 쿠버네티스 대응

```
docker-compose.yml  service     →  Deployment + Service
environment / DB_PATH           →  ConfigMap
ports: "8000:8000"              →  Service + kubectl port-forward
docker compose up               →  kubectl apply  다음에  terraform apply
```

### 11주 — 쿠버네티스 개념 + kind + YAML

객체를 손으로 만져본 뒤에 IaC를 붙인다. apply부터 시작하면 plan이 안 읽힌다.

알아둘 객체 (구현도 이 4개 + namespace):

| 객체 | 한 줄 |
|------|--------|
| Namespace | 이 프로젝트 리소스를 모아 두는 칸. `ai-log-analyzer` |
| Pod | 컨테이너가 도는 최소 단위. 직접 만들지 않고 Deployment가 만든다 |
| Deployment | 복제 수, 이미지, 재시작. Compose service에 가장 가깝다 |
| Service | 클러스터 안 고정 이름/포트. Pod IP가 바뀌어도 찾아준다 |
| ConfigMap | `DB_PATH` 같은 설정을 코드와 분리 |

할 것:

1. kind 설치, 클러스터 1개 (`kind create cluster --name log-analyzer`)
2. FastAPI 이미지를 kind에 넣기 (`kind load docker-image`)
3. YAML: `k8s/namespace.yaml`, `configmap.yaml`, `deployment.yaml`, `service.yaml`
4. Deployment replicas는 **1**. SQLite는 파일이라 복제하면 데이터가 갈라진다
5. `kubectl apply -f k8s/` 후 `kubectl port-forward`로 `/logs/stats` 확인
6. Ollama는 **호스트에 둔다**. 클러스터에 모델을 넣지 않는다

하지 말 것: Ingress, HPA, PersistentVolume, Operator, Strimzi, Ollama를 클러스터에.

### 12주 초 (2~3일) — Terraform (IaC)

IaC: 원하는 상태를 파일로 남기고 apply한다. 클릭이나 `kubectl` 기억에 의존하지 않는다.

Terraform을 쓰는 이유: 공고에 적힌 이름이 Terraform이다. 로컬 CLI는 무료이고, provider `hashicorp/kubernetes`도 오픈소스다.

```
kind 클러스터 (kind CLI로 이미 만듦. terraform이 클러스터를 만들지 않음)
        ↓ kubeconfig
terraform apply  →  namespace / ConfigMap / Deployment / Service
```

할 것:

1. `terraform/` 디렉터리. provider는 `hashicorp/kubernetes` **하나**
2. kubeconfig는 로컬 kind (`kind-log-analyzer`)
3. 11주 YAML과 **같은 리소스만** 선언. 새 기능은 넣지 않는다
4. `terraform init` → `plan` → `apply` → `destroy` 한 바퀴
5. plan에 Deployment/Service가 보이는지, `kubectl get pods -n ai-log-analyzer`로 확인
6. 노트 한 페이지: `kubectl apply`와 `terraform apply`가 같은 Kubernetes API를 친다

하지 말 것: AWS/GCP 모듈, EKS/GKE, terraform으로 kind 생성, Helm provider, 원격 state(S3), Strimzi.

### 12주 중 (하루) — Helm, 차트 하나만 설치

Helm = k8s용 apt/homebrew. 남이 만든 차트 + `values.yaml`로 설치한다.

할 것:

- `helm repo add` 후 Prometheus 커뮤니티 차트 **하나** `helm install`
- `values.yaml`에 리소스 제한 정도만 적는다 (풀 스택 커스터마이즈 아님)
- `helm list` / `helm uninstall` 한 바퀴

하지 말 것: FastAPI 차트 작성, kube-prometheus-stack 전체, Strimzi, Terraform `helm_release`.

개념만 읽고 넘어갈 것: GitOps(ArgoCD). git에 올린 매니페스트를 컨트롤러가 apply하는 다음 단계다. 공고에 자주 나오지만 12주 구현은 아니다.

### 12주 후반 — 관측 + 문서

- FastAPI `/metrics` 하나 (요청 수)
- README: Compose 경로 / kind+Terraform 경로
- 아키텍처: 파일 → (Kafka on Compose) → SQLite → API(kind) → LLM(호스트)

하지 말 것: Kafka를 kind에 재배포, 클라우드 모니터링 SaaS.

---

## 주차별 산출물

- 1–2주: 파서 초안, Git 저장소
- 3–4주: `src/parser.py`, `src/etl.py`, `src/logs.db`
- 5–6주: `api/log_db_to_api.py`, `docker/`, `api/test_api.py`
- 7–8주: 요약 API, Ollama 연동, 간단한 RAG 프롬프트
- 9–10주: kafka producer/consumer, MLflow 실험 몇 건, GitHub Actions
- 11주: `k8s/*.yaml`, kind에 FastAPI 1개
- 12주: `terraform/*.tf`, Helm으로 Prometheus 차트 1개, `/metrics`, README / 아키텍처

---

## Kafka 범위 한 줄

로그 파일을 직접 읽던 자리를 topic으로 바꿀 뿐, 저장소와 API는 바꾸지 않는다. kind 위 Kafka(Strimzi)는 하지 않는다.

## Kubernetes / IaC 범위 한 줄

Compose의 FastAPI를 kind에 YAML로 올리고, 같은 리소스를 Terraform으로 한 번 더 선언한다. Helm은 Prometheus 차트를 설치만 한다. 클라우드와 Strimzi는 없다.
