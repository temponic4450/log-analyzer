# AI/MLOps 전환 로드맵 (2차 개정, 13주)

목표: 인프라/ETL 경험을 기반으로 MLOps Engineer 또는 AI Platform Engineer로 전환  
프로젝트: `log-analyzer`  
기준일: 2026-12-03  
바탕: `docs/20261003/20261003_ai_mlops_study_roadmap_12weeks.pdf` (10/3 스냅샷, 최신). 10/3 판은 8/28 개정판의 9–12주 계획을 그대로 두고 7–8주 완료만 반영했으므로, 주차별 세부는 `docs/20260828/ai_mlops_study_roadmap_12weeks.md` 에서 가져왔다. 두 파일 모두 덮어쓰지 않는다.

## 왜 다시 고쳤나

8/28·10/3 로드맵은 플랫폼·인프라 쪽(컨테이너, K8s, IaC, CI, 모니터링)은 MLOps 공고와 잘 맞는다.
빠진 것은 MLOps의 핵심인 **모델의 생애주기**다.

| 빠진 것 | 지금 상태 | 이번 개정 |
|---------|-----------|-----------|
| 학습하는 모델 | Ollama `gemma2:2b` 에 프롬프트만 보냄 | 10주: 로그 이상 탐지 모델 1개 |
| 실험 추적 → 레지스트리 → 배포 | "MLflow에 프롬프트 실험 몇 건" | 10주: MLflow 레지스트리에서 모델을 불러 FastAPI가 서빙 |
| 모델 모니터링 | API 헬스, 요청 수 | 12주: 예측 분포 지표 1개 추가 |
| 서버 구성 자동화 | 없음 | 13주: Ansible로 Linux 서버에 Compose 스택 배포 |

바꾸지 않는 원칙: 각 주는 **최소 구현 1개**. 클라우드 클러스터 없음. Strimzi 없음. Ollama 요약(7–8주)은 LLM 활용 사례로 그대로 둔다.

최종 포트폴리오 흐름:

```
access.log → Kafka(Compose) → ETL → SQLite
                                     ├─ 학습(IsolationForest) → MLflow 레지스트리
                                     └─ FastAPI ─ /logs /stats /summary(Ollama) /anomaly(모델)
배포 경로 1 로컬 K8s : kind + Terraform + Helm(Prometheus)
배포 경로 2 온프레미스 : Ansible → Linux 서버 → docker compose
```

## 지금 위치

| 주차 | 내용 | 상태 |
|------|------|------|
| 1–6주 | Python/Git, 파서+ETL, FastAPI+Docker+pytest | 완료 |
| 7–8주 | Ollama 요약 / 에러 설명 | 완료 (2026-10-03) |
| 9주 | Kafka 최소 구성 | 진행 중. 1단계(브로커+토픽) 완료 2026-12-03 |
| 10주 | **이상 탐지 모델 + MLflow + CI** | 예정 (개정) |
| 11주 | kind + YAML | 예정 (원본 유지) |
| 12주 | Terraform + Helm + 관측(**모델 지표 추가**) | 예정 (일부 개정) |
| 13주 | **Ansible** | 예정 (신규) |

---

## 9주 — Kafka 최소 구성 (진행 중, 범위 변경 없음)

`docs/kafka/kafka_concept_flow.pdf`, `docs/kafka/kafka_compose_setup.md` 참고.

| 단계 | 내용 | 담당 | 상태 |
|------|------|------|------|
| 1 | Compose에 Kafka(KRaft) 1대 + `access-logs` 토픽 | Claude | 완료 (PR #1) |
| 2 | producer: `test_access.log` → 토픽 | ian 작성, Claude 리뷰 | 다음 |
| 3 | consumer: 토픽 → `LogParser` + `ETLModule` → `logs.db`, `/stats` 확인 | ian 작성, Claude 리뷰 | 예정 |
| 4 | 작업 기록 | Claude | 예정 |

하지 말 것: Schema Registry, Kafka Streams, 파티션 여러 개, Kafka를 K8s에.

---

## 10주 — 이상 탐지 모델 + MLflow + CI (개정)

이 주가 로드맵을 "인프라 포트폴리오"에서 "MLOps 포트폴리오"로 바꾸는 자리다.

### 모델: 작게, 대신 학습·평가·등록·서빙을 한 바퀴

- 피처: `logs` 테이블을 **분 단위**로 집계 → 요청 수, 4xx 비율, 5xx 비율, 고유 IP 수, 평균 `size`
- 모델: scikit-learn `IsolationForest` (라벨 없는 이상 탐지라 로그에 맞다)
- 데이터: 샘플 로그가 작으면 정상 패턴 + 일부러 만든 에러 폭주 구간을 섞은 합성 로그를 스크립트로 생성
- 평가: 합성으로 넣은 폭주 구간을 얼마나 잡는지(재현율) 한 숫자만 본다

### MLflow

- Compose에 MLflow 서버 1개 추가 (백엔드 SQLite, 아티팩트는 로컬 볼륨)
- `train.py` 실행마다 파라미터(`contamination`, `n_estimators`), 지표(재현율), 모델을 기록
- 가장 나은 실행을 레지스트리에 `log-anomaly` 로 등록, alias `champion`
- 원본의 "프롬프트 실험 기록"은 선택. 하면 같은 MLflow에 실험 하나 더 두는 정도

### 서빙

- FastAPI 에 `GET /api/v1/logs/anomaly` : 최근 N분 집계 → `models:/log-anomaly@champion` 로 예측 → 이상 구간 목록
- 모델 주소는 환경변수 `MLFLOW_TRACKING_URI`. 연결 실패 시 503 (Ollama 때와 같은 패턴)
- pytest: 모델을 가짜 객체로 바꿔 끼운 엔드포인트 테스트 1개

### GitHub Actions

- push 시 pytest + Docker 이미지 빌드. 원본 그대로

하지 말 것: 딥러닝, 피처 스토어(Feast), Kubeflow, 하이퍼파라미터 탐색 도구, 실시간(Kafka 직결) 추론.  
개념만 읽을 것: Airflow로 `train.py` 를 매일 돌리는 재학습 파이프라인. `study/airflow` 경험과 이어지지만 구현은 13주 이후.

---

## 11주 — 쿠버네티스 개념 + kind + YAML (원본 유지)

- kind 클러스터 1개, FastAPI 이미지 `kind load docker-image`
- `k8s/namespace.yaml`, `configmap.yaml`, `deployment.yaml`, `service.yaml`
- replicas 1 (SQLite 파일이라 복제하면 데이터가 갈라진다)
- Ollama와 MLflow는 **호스트(Compose)에 둔다**. ConfigMap 의 `OLLAMA_HOST`, `MLFLOW_TRACKING_URI` 를 `host.docker.internal` 로
- `kubectl port-forward` 로 `/stats`, `/anomaly` 확인

하지 말 것: Ingress, HPA, PersistentVolume, Operator, MLflow를 클러스터에.

---

## 12주 — Terraform + Helm + 관측 (일부 개정)

### 12주 초 (2~3일) — Terraform

원본 그대로: provider `hashicorp/kubernetes` 하나로 11주 YAML 과 **같은 리소스**를 선언하고 `init → plan → apply → destroy` 한 바퀴.

선택 과제 (시간이 남을 때만, 원본에서는 "하지 말 것"이었던 항목):

- `tehcyx/kind` provider 로 클러스터 자체도 `terraform apply` 로 생성
- `hashicorp/helm` provider 의 `helm_release` 로 아래 Prometheus 차트 설치
- 둘 다 하면 `terraform destroy && terraform apply` 한 번으로 환경 전체가 다시 선다. 데모 효과는 크지만 provider 가 셋이 되니 기본 과제가 끝난 뒤에만

### 12주 중 (하루) — Helm

원본 그대로: Prometheus 커뮤니티 차트 하나 `helm install`, `values.yaml` 은 리소스 제한 정도.

### 12주 후반 — 관측 + 문서

- FastAPI `/metrics`: 요청 수 (원본)
- **추가**: `/anomaly` 호출마다 이상 판정 비율을 게이지 하나로 노출 (`anomaly_ratio`). 평소보다 튀면 모델이나 데이터가 바뀌었다는 신호 → 드리프트 감시의 가장 작은 형태
- README: Compose 경로 / kind+Terraform 경로
- 아키텍처 그림 갱신

하지 말 것: Evidently 같은 드리프트 도구 전체 도입, 클라우드 모니터링 SaaS, Kafka를 kind에.

---

## 13주 (3~4일) — Ansible로 온프레미스 배포 (신규)

Terraform 과 역할을 나눈다.

| 도구 | 맡는 것 | 이 프로젝트에서 |
|------|---------|-----------------|
| Terraform | 무엇이 존재해야 하는가 (클러스터, 리소스) 를 선언, state 로 추적 | kind 위 K8s 리소스 |
| Ansible | 서버를 어떻게 설정하는가 (패키지, 파일, 서비스) 를 순서대로, 멱등하게 | Linux 서버에 Compose 스택 |

대상: `docker-compose.yml` 주석에 있는 Linux 개발 서버(10.0.200.100). 쓸 수 없으면 Mac 에서 Multipass/Vagrant 로 Ubuntu VM 1대.

할 것:

1. `ansible/inventory.ini`, `ansible/site.yml`, 역할(role) 2개: `docker`, `log_analyzer`
2. `docker` 역할: Docker Engine + compose 플러그인 설치, 사용자 docker 그룹
3. `log_analyzer` 역할: 저장소 코드 복사, `.env` 를 템플릿(`.j2`)으로 배포, `docker compose up -d`
4. Kafka `KAFKA_ADVERTISED_LISTENERS` 의 호스트 주소를 변수 `kafka_advertised_host` 로. Mac 은 `localhost`, 서버는 서버 IP. 9주 1단계 가이드에서 남긴 숙제를 여기서 푼다
5. 방화벽: 8000(API), 9092(Kafka) 열기
6. 같은 플레이북을 두 번 돌려 두 번째에 `changed=0` 인지 확인 (멱등성)
7. Ollama 설치와 모델 pull 은 선택 (서버 사양에 따라)

하지 말 것: Ansible 로 K8s 구성(kubespray), AWX/Tower, Vault 연동, 여러 서버 그룹.

---

## 주차별 산출물

- 9주: `docker-compose.yml` Kafka, `etl/producer.py`, `etl/consumer.py`
- 10주: `ml/features.py`, `ml/train.py`, Compose MLflow, `/api/v1/logs/anomaly`, `.github/workflows/ci.yml`
- 11주: `k8s/*.yaml`
- 12주: `terraform/*.tf`, Helm Prometheus, `/metrics` (`anomaly_ratio` 포함), README
- 13주: `ansible/` (inventory, site.yml, roles 2개)

## 범위 한 줄

모델은 하나(IsolationForest), 레지스트리는 MLflow 하나, 배포 경로는 둘(kind+Terraform, 서버+Ansible). 클라우드, Strimzi, 딥러닝은 없다.
