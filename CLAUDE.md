# log-analyzer

Apache Common Log를 파싱해 SQLite에 적재하고(ETL), FastAPI로 조회·통계·Ollama 요약을 제공하는 학습 프로젝트.

## 구조

- `etl/` — `parser.py`(LogParser) → `etl.py`(ETLModule: extract/transform/load) → `run.py`(실행 진입점). 산출물은 `etl/logs.db`.
  - `parser_old.py`, `parser_case1.py`는 이전 버전 참고용이며 어디서도 import하지 않는다.
- `api/` — `log_db_to_api.py`가 실제 API(`/api/v1/logs`, `/stats`, `/stats-ip`, `/summary`, `/errors`, `/anomaly`). `/anomaly`는 `MLFLOW_TRACKING_URI`의 `log-anomaly@champion`으로 `ANOMALY_DB_PATH`(기본 `ml/data/train_logs.db`)의 마지막 N분을 채점한다. `main.py`는 더미 데이터 연습용.
- `ml/` — 10주차 이상 탐지. `synth_logs.py`가 합성 로그(에러 폭주·404 스캔·트래픽 폭증 + 분 단위 라벨)를 만들어 기존 ETL로 `ml/data/train_logs.db`(logs + labels)에 적재. `ml/data/`는 git 제외, `etl/logs.db`는 건드리지 않는다. `features.py`가 분 단위 피처(학습·서빙·드리프트 공용), `train.py`가 IsolationForest 학습 → MLflow 기록 → 레지스트리 `log-anomaly@champion`.
- `tests/fixtures/` — 샘플 로그(`test_access.log`).
- `docker/` — 빌드 컨텍스트는 루트. 컨테이너는 `DB_PATH=/app/etl/logs.db`, Ollama는 `host.docker.internal:11434`.
- `etl/logs.db`는 git에 포함된다. Docker 이미지가 `etl/`을 복사해 쓰므로 무시 목록에 넣지 않는다.

## 개발 환경

- Python 3.14 (Dockerfile의 `python:3.14-slim`과 맞춤), `.venv`는 uv로 만든다.

```bash
uv venv --python 3.14 .venv
uv pip install --python .venv/bin/python -r requirements.txt
```

- 의존성은 루트 `requirements.txt`(로컬 `.venv` 전체 `pip freeze`) 하나로 관리한다. 패키지를 추가하면 `uv pip freeze --python .venv/bin/python > requirements.txt` 로 다시 만든다.
- 예외: Docker API 이미지(python:3.14-slim)는 `docker/requirements-api.txt`(fastapi, uvicorn, httpx, pytest, mlflow-skinny, scikit-learn, skops, pandas)만 쓴다. kafka·matplotlib 등 학습·개발용은 넣지 않는다. 10주차 /anomaly 때문에 alpine 에서 slim 으로 바꿨다(sklearn 은 musl cp314 휠이 없다).

## 실행

```bash
# ETL: etl/ 안에서 실행 (from parser import ... 를 쓰기 때문)
cd etl && ../.venv/bin/python run.py

# API
cd api && ../.venv/bin/uvicorn log_db_to_api:app --reload

# 합성 학습 데이터 (루트에서, 기본 3일치 seed 42)
.venv/bin/python ml/synth_logs.py

# 학습 + MLflow 기록/등록 (MLflow 가 http://localhost:5001 에 떠 있어야 함)
.venv/bin/python ml/train.py

# 테스트 (루트에서)
.venv/bin/python -m pytest api ml

# Docker
docker compose -f docker/docker-compose.yml up --build
```

## 규칙

### 변경 시각 주석

코드를 추가하거나 고칠 때, 그 블록(설명 주석 포함) 바로 위에 호스트 시각을 한 줄 남긴다.
시각은 편집 시점에 `date '+%Y-%m-%d %H:%M:%S %z'` 로 읽는다. 추측하지 않는다.

```python
# 2026-10-03 16:25:43 +0900
# 이 블록이 하는 일을 적는 기존 스타일 주석
def ask_ollama(prompt: str) -> str:
    ...
```

- 한 번에 넣은 연속 블록마다 한 줄. 같은 시각의 변경이 파일 안에서 떨어져 있으면 각 블록 위에 같은 시각을 적는다.
- 주석 문법은 그 파일의 것을 따른다. Python은 `#`, YAML은 `#`.
- 기존 코드의 시각은 바꾸지 않는다. 그 블록을 다시 고치면 새 시각을 그 수정분 위에 추가한다.

### docs 폴더 분류

`docs/`에 문서를 새로 쓰거나 옮길 때 루트에 바로 두지 않는다. 기존 스냅샷은 덮어쓰지 않고 오늘 폴더에 새 파일을 만든다.
날짜는 `date '+%Y%m%d'` 로 읽는다. 추측하지 않는다.

- **기록** — 작업 기록, 진행 스냅샷, 그날의 로드맵 점검은 `docs/YYYYMMDD/`에 둔다. PDF 생성 스크립트와 그림도 같은 날짜 폴더에 둔다.
  - 예: `docs/20261003/worklog_20261003.pdf`, `docs/20260822/worklog_20260822.md`
- **가이드** — 소프트웨어·구성 요소 설명은 `docs/<이름>/`에 둔다. 현재 `fastapi`, `ollama`, `parser`, `docker`, `kafka`. 새 주제는 그 이름으로 폴더를 만든다.
  - md, pdf, 생성 스크립트, `assets/`, `diagrams/`를 그 폴더 안에 같이 둔다.
  - 예: `docs/fastapi/fastapi_guide.md`, `docs/fastapi/assets/fastapi_stack.png`, `docs/fastapi/diagrams/fastapi_stack.dot`
