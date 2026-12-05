# 작업 보고서 — 2026-12-05 (10주차 이상 탐지 + MLflow)

프로젝트: log-analyzer  
범위: 10주차 IsolationForest + MLflow + /anomaly + CI, 1–7단계 (2026-12-05 14:17 ~ 20:10 KST)  
관련 PR: #11(MLflow Compose + 합성 로그), #12(features.py), #13(train.py + requirements), #14(/anomaly + slim), #16(CI + Trivy)

---

## 1. 작업 개요

9주차까지는 로그를 모으고 조회만 했다. 10주차는 "지금 이상한가?"를 모델이 판단하게 했다.

```
synth_logs.py → ETL → ml/data/train_logs.db → features.py(분 단위 피처)
  → train.py(IsolationForest) → MLflow(기록 + 레지스트리 log-anomaly@champion)
  → API /api/v1/logs/anomaly (champion 로드 → 마지막 N분 채점)
```

학습과 서빙이 같은 `features.py` 를 쓴다. 15주차 드리프트 감시도 이 파일과 `reference_bins.json` 을 다시 쓴다.

### 만든/고친 파일

| 파일 | 역할 | 단계 | 작성 |
|------|------|------|------|
| `docker/docker-compose.yml` | `mlflow` 서비스(v3.18.0, sqlite + 볼륨 `mlflow-data`) | 1 | Claude |
| `ml/synth_logs.py`, `ml/test_synth_logs.py` | 합성 로그 + 분 단위 라벨 생성 | 2 | Claude |
| `ml/features.py` | 분 단위 피처 5개 | 3 | ian (TODO 스켈레톤) |
| `ml/train.py` | 학습 → 평가 → MLflow 기록 → champion 승격 | 4 | ian (TODO 스켈레톤) |
| `requirements.txt` | 개발 의존성 단일 파일(.venv 전체 freeze) | 4 | Claude |
| `api/log_db_to_api.py` `/anomaly` | champion 으로 마지막 N분 채점 | 5 | ian (TODO 스켈레톤) |
| `docker/Dockerfile`, `docker/requirements-api.txt` | alpine → slim, API 전용 의존성 | 5 | Claude |
| `.github/workflows/ci.yml` | pytest + docker build + Trivy | 6 | Claude |

테스트 파일(`ml/test_features.py`, `ml/test_train.py`, `api/test_anomaly.py`)은 Claude 가 먼저 쓰고, ian 이 그 테스트를 통과하도록 본문을 채웠다. 리뷰는 Claude.

---

## 2. 단계별 내용

### 1단계 — MLflow Compose (PR #11)

- `ghcr.io/mlflow/mlflow:v3.18.0`, backend 는 sqlite, 아티팩트는 named volume `mlflow-data`.
- Mac 의 5000 포트는 AirPlay 수신기가 쓰고 있었다. 호스트 포트를 **5001** 로 바꿨다. Mac 에서는 `http://localhost:5001`, 컨테이너끼리는 `http://mlflow:5000`.
- MLflow 3.x 는 Host 헤더를 검사한다. `--allowed-hosts` 에 `localhost:5001, mlflow:5000, 192.168.*` 등을 넣었다(`mlflow:5000` 은 200, 낯선 호스트는 403 확인).

### 2단계 — 합성 로그 (PR #11)

- 문제: `etl/logs.db` 는 100행, 1분에 1건뿐이라 분 단위 학습이 불가능했다.
- `ml/synth_logs.py` 가 정상 트래픽에 이상 3종(에러 폭주 `error_burst`, 404 스캔 `scan_404`, 트래픽 폭증 `traffic_spike`)을 섞어 로그 파일을 만들고, 기존 ETL 로 `ml/data/train_logs.db` 에 적재한다. 라벨은 `labels(minute, is_anomaly, kind)`.
- 기본 3일치 seed 42 = 142,869줄, 이상 133/4320분. `ml/data/` 는 git 제외, git 에 있는 `etl/logs.db` 는 건드리지 않는다.

### 3단계 — features.py (PR #12, ian)

- 분 단위 피처: `req_count, ratio_4xx, ratio_5xx, unique_ips, avg_size` (모두 float).
- 리뷰에서 고친 것: `add_minute` 가 호출자의 DataFrame 을 바꾸고 있었다(복사 전에 컬럼 대입). 복사를 먼저 하도록 고치고, 원본이 안 바뀌는지 보는 테스트를 추가했다.

### 4단계 — train.py (PR #13, ian)

- 시간 순서로 70/30 분할(섞으면 미래가 학습에 새어 들어간다) → IsolationForest → recall/precision/f1 + 종류별 recall.
- MLflow 에 파라미터·지표·`reference_bins.json`(피처별 10구간 히스토그램)·모델(signature 포함)을 기록하고, recall ≥ 0.8 이면 레지스트리 `log-anomaly` 에 alias `champion` 을 붙인다. Mac 에서 **v1 이 champion** 으로 등록됐다.
- 결과: 테스트 구간 **recall 1.0 / precision 0.72**.
- 걸린 점: MLflow 3.18 은 sklearn 모델을 skops 형식으로 저장한다. IsolationForest 는 `skops_trusted_types=["sklearn.tree._tree.Tree"]` 가 없으면 저장에 실패한다.
- 의존성: 루트 `requirements.txt`(로컬 `.venv` 전체 freeze) 하나로 통일하고 `api/requirements.txt` 는 없앴다.

### 5단계 — /anomaly API (PR #14, ian)

- `GET /api/v1/logs/anomaly?minutes=N`: champion 을 처음 한 번 로드해 캐시하고, `ANOMALY_DB_PATH` 의 **DB 기준** 마지막 N분(벽시계 기준 아님)을 채점한다. MLflow 에 닿지 못하면 503.
- signature 가 int64 를 거부하므로 피처를 float 로 보내야 한다.
- 테스트 `api/test_anomaly.py` 는 가짜 모델을 쓰고, 503 은 닿지 않는 포트로 확인한다.
- Mac 에서 ian 이 curl 로 확인: 마지막 10분 중 `anomaly_count` 1.

#### alpine → slim 으로 바꾼 이유

scikit-learn 1.9.1(그리고 onnxruntime)에 musl(alpine)용 Python 3.14 휠이 없다. alpine 에서는 소스 컴파일이 필요해 빌드가 느리고 깨지기 쉽다. 다단계 빌드, sklearn 없이 서빙, `mlflow models serve` 별도 컨테이너, ONNX 도 검토했지만 ian 이 **A안 python:3.14-slim** 을 골랐다. 이미지가 커지는 대신 보안은 apt 업그레이드 + CI 의 Trivy 스캔으로 챙긴다. API 이미지는 `docker/requirements-api.txt`(fastapi, uvicorn, httpx, pytest, mlflow-skinny, scikit-learn, skops, pandas)만 설치한다.

### 6단계 — CI + Trivy (PR #16)

- `.github/workflows/ci.yml`: main push 와 PR 에서 실행.
  - `test` 잡: uv 로 Python 3.14 + 루트 requirements → `pytest api ml` (합성 DB 없이 돈다).
  - `docker` 잡: 이미지 build → import 스모크 → Trivy v0.77.0(action 은 SHA 고정), HIGH/CRITICAL 이고 고칠 수 있는 것만 실패 처리. 이미지는 push 하지 않는다.
- 첫 실행 실패: HIGH 5건이 모두 **pip 이 안에 들고 있는** urllib3·msgpack·setuptools 였다. 앱은 pip 을 쓰지 않으므로 설치 뒤 `pip uninstall -y pip` 로 지웠다 → 통과. main 4310771 CI 초록.

---

## 3. 결정한 것

| 결정 | 고른 것 | 이유 |
|------|---------|------|
| 학습 데이터 | 합성 로그 + 별도 DB | 실제 DB 는 1분 1건이라 학습 불가, git 의 `etl/logs.db` 보호 |
| 역할 분담 | 인프라·생성기·CI 는 Claude, 피처·학습·API 는 ian | 면접에서 설명할 코드는 직접 작성 |
| 개발 의존성 | 루트 `requirements.txt` 하나 | 파일 여러 개가 서로 어긋나는 문제 방지 |
| API 이미지 | python:3.14-slim | musl cp314 휠 없음, 단순한 쪽 선택 |
| 보안 스캔 | Trivy, pip 제거 | 앱이 쓰지 않는 도구의 CVE 는 지우는 게 가장 깔끔 |

---

## 4. 남은 것 / 알게 된 것

- **학습 구간 traffic_spike recall 0.45** (열린 문제). 요청 수만 늘고 비율은 정상이라 IsolationForest 가 잘 못 잡는다. 후보: 직전 N분 대비 변화량 피처, contamination 조정, 종류별 규칙과 병행.
- precision 0.72: 오탐이 약 28%. 운영 알림에 쓰려면 임계값 조정이 필요하다.
- 실제 로그가 아닌 합성 로그로 학습했다. 실제 트래픽 분포와 다르면 15주차 드리프트 감시에서 드러날 것이다.
- Mac Docker 의 slim 이미지 빌드는 CI 에서 확인했다(Mac 에서 직접 빌드는 아직).
- 원격 장치에서 git 을 쓸 때는 삭제 권한을 먼저 받아야 `.git/HEAD.lock` 이 남지 않는다.

---

## 5. 다음

1. 11주차 시작 (로드맵 4차 개정, `docs/20261205/ai_mlops_study_roadmap_17weeks.md`).
2. 11주차부터 스켈레톤을 더 얇게: 함수 본문·이름은 덜 주고 주석 안내 위주. ian 이 직접 쓴 뒤 Claude 버전과 비교한다.
3. 여유가 되면 traffic_spike 피처 개선 → 새 버전 학습 → champion 비교 승격.
