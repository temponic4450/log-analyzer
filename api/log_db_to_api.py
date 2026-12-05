from fastapi import FastAPI, HTTPException, Query
from datetime import datetime
import json
import sqlite3
from typing import List, Optional
import os
from pathlib import Path
import httpx

# 2026-10-03 16:51:09 +0900
# 대문자 고정값은 import 바로 아래에 모은다.

# 1. 현재 파일(log_db_to_api.py)이 있는 api/ 폴더의 절대 경로
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))

# 2. 프로젝트 최상위 루트(log-analyzer/) 절대 경로 (api/ 의 부모 폴더)
BASE_DIR = os.path.dirname(CURRENT_DIR)

# 3. logs.db 파일의 절대 경로
# 2026-10-03 17:38:47 +0900
# ETL 산출물은 etl/logs.db 다. src 는 역할이 안 보여서 폴더 이름을 바꿨다.
DB_PATH = os.environ.get("DB_PATH", os.path.join(BASE_DIR, "etl", "logs.db"))

# 2026-10-03 16:25:43 +0900
# Ollama는 FastAPI와 별도 프로세스로 이 PC에서 떠 있다.
# 로컬 기본 주소는 http://127.0.0.1:11434 이다.
# 주소와 모델을 환경변수로 빼 두면, 나중에 Docker에서는 호스트 주소만 바꾸면 된다.
# 끝의 / 는 붙여도 되고 빼도 되게 제거한다. 아래에서 /api/chat 을 이어 붙이기 때문이다.
OLLAMA_HOST = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434").rstrip("/")
OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "gemma2:2b")

# 2026-10-03 16:48:19 +0900
# 가이드의 요약 JSON 키. gemma2:2b 는 이 이름을 자주 빠뜨리거나 다른 키로 바꾼다.
SUMMARY_JSON_KEYS = ("severity", "headline", "error_rate_note", "next_check")

app = FastAPI(title="AI Log Analyzer API")

def get_db_connection():
    # 부모 폴더가 없으면 sqlite3가 "unable to open database file"만 내고 끝난다.
    # Docker에서 경로가 엇갈렸을 때 원인을 바로 볼 수 있게 경로를 먼저 확인한다.
    if not os.path.exists(DB_PATH):
        raise FileNotFoundError(f"DB 파일을 찾을 수 없습니다: {DB_PATH}")
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row # 결과를 dict 형태로 받기 위함.
    return conn

# 1. 정제된 로드 데이터 조회
@app.get("/api/v1/logs")
def get_logs(
    status_code : Optional[int] = Query(None, description="HTTP 상태 코드 필터"),
    limit : int = Query(100, ge=1, le=1000, description="조회할 최대 개수")       
):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    if status_code is not None:
        query = "SELECT * FROM logs WHERE status = ? LIMIT ?"
        cursor.execute(query, (status_code,limit))
    else:
        query = "SELECT * FROM logs LIMIT ?"
        cursor.execute(query, (limit,))
        
    rows = cursor.fetchall()
    conn.close()
    
    # sqlite3.Row 객체를 dict list 형태로 반환
    log = [dict(row) for row in rows]
    return {"total": len(log), "logs": log}


# 2. 로그 통계 분석 API (에러 비율 )
@app.get("/api/v1/logs/stats")
def get_log_stats():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT status, count(*) as count from logs group by status")
    
    stats = cursor.fetchall()
    
    conn.close()
    
    return {"status_distribution": [dict(row) for row in stats]}

# 3. 로그 통계 분석 API (최다 요청 IP 등)
@app.get("/api/v1/logs/stats-ip")
def get_log_stats_ip():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT ip, count(*) as count from logs group by ip")
    
    stats = cursor.fetchall()
    
    conn.close()
    
    return {"ip_distribution": [dict(row) for row in stats]}


# 2026-10-03 16:25:43 +0900
# 2026-10-03 16:48:19 +0900
# response_format 을 넘기면 Ollama payload 의 format 이 된다.
# "json" 은 본문을 JSON 문법으로만 만들게 한다. 키 이름까지 강제하지는 않는다.
# 안 넘기면 기존처럼 자유 문장이다. /errors 는 이 기본값을 쓴다.
def ask_ollama(prompt: str, response_format: Optional[str] = None) -> str:
    # Ollama 채팅 API. 공식 경로: POST {OLLAMA_HOST}/api/chat
    # stream: false
    #   true 면 토큰이 생길 때마다 줄 단위로 끊겨 온다. FastAPI가 모아서 JSON으로 주기 어렵다.
    #   false 면 생성이 끝난 뒤 JSON 하나를 통째로 받는다.
    url = f"{OLLAMA_HOST}/api/chat"
    payload = {
        "model": OLLAMA_MODEL,
        "messages": [
            # role: user 는 "사람이 모델에게 보낸 말"이다. system/assistant 와 구분된다.
            {"role": "user", "content": prompt}
        ],
        "stream": False,
    }
    # 2026-10-03 16:48:19 +0900
    # format 이 있을 때만 넣는다. 키 검사는 호출한 쪽에서 한다.
    if response_format:
        payload["format"] = response_format

    try:
        # 모델이 메모리에 없으면 첫 호출은 로딩 때문에 수십 초 걸린다.
        # 그 시간을 포함해 120초까지 기다린다. 넘기면 TimeoutException.
        response = httpx.post(url, json=payload, timeout=120.0)
    except httpx.ConnectError:
        # 프로세스가 꺼져 있거나 주소가 틀리면 연결 자체가 실패한다.
        raise HTTPException(
            status_code=503,
            detail=f"Ollama에 연결하지 못했습니다: {OLLAMA_HOST}",
        )
    except httpx.TimeoutException:
        raise HTTPException(
            status_code=504,
            detail="Ollama 응답이 시간 안에 오지 않았습니다.",
        )

    # 200이 아니면 모델 이름 오타, 메모리 부족 등 Ollama 쪽 오류다.
    # FastAPI가 그 본문을 그대로 성공처럼 넘기지 않게 502로 바꾼다.
    if response.status_code != 200:
        raise HTTPException(
            status_code=502,
            detail=f"Ollama가 {response.status_code}을 반환했습니다: {response.text}",
        )

    body = response.json()
    # /api/chat 의 문장은 최상위가 아니라 message.content 안에 있다.
    # 예: {"message": {"role": "assistant", "content": "요약 문장..." }, "done": true}
    message = body.get("message") or {}
    content = message.get("content")
    if not content:
        raise HTTPException(status_code=502, detail="Ollama 응답에 문장이 없습니다.")
    return content.strip()





# 2026-10-03 16:48:19 +0900
def parse_summary_json(raw: str) -> Optional[dict]:
    # JSON 문법 실패, 객체가 아님, 키가 빠짐, 값이 빈 문자열이면 None.
    # None 이면 호출한 쪽이 원문을 summary_raw 로 200에 담는다. 500으로 끝내지 않는다.
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError:
        return None
    if not isinstance(parsed, dict):
        return None
    cleaned = {}
    for key in SUMMARY_JSON_KEYS:
        value = parsed.get(key)
        if not isinstance(value, str) or not value.strip():
            return None
        cleaned[key] = value.strip()
    return cleaned


# 4. 상태 코드 분포를 JSON 키로 요약
# http://127.0.0.1:8000/api/v1/logs/summary
@app.get("/api/v1/logs/summary")
def summarize_log_stats():
    # get_log_stats() 는 GET /api/v1/logs/stats 와 같은 함수다.
    # 여기서 다시 SQL을 쓰지 않는 이유: 요약에 넣는 숫자와 /stats 응답이 어긋나지 않게 하려고.
    stats = get_log_stats()
    distribution = stats["status_distribution"]

    # 로그 원문(ip, path, 한 줄 전체)은 넣지 않는다.
    # 상태 코드와 건수만 넣어야 모델이 없는 원인을 지어내지 않는다.
    # 2026-10-03 16:48:19 +0900
    # format: json 은 문법만 맞춘다. 아래 네 키는 프롬프트로 요청하고, 검사는 parse_summary_json 이 한다.
    prompt = (
        "다음은 웹 액세스 로그의 HTTP 상태 코드별 건수다.\n"
        f"{distribution}\n"
        "이 숫자만 보고 아래 키만 가진 JSON 객체로 답해라.\n"
        "severity, headline, error_rate_note, next_check\n"
        "값은 모두 한국어 문장이다. JSON 외의 문장은 쓰지 마라. "
        "표에 없는 원인이나 경로는 추측하지 마라."
    )
    raw = ask_ollama(prompt, response_format="json")
    parsed = parse_summary_json(raw)
    if parsed is None:
        return {
            "model": OLLAMA_MODEL,
            "status_distribution": distribution,
            "summary_raw": raw,
        }

    return {
        "model": OLLAMA_MODEL,
        "status_distribution": distribution,
        "severity": parsed["severity"],
        "headline": parsed["headline"],
        "error_rate_note": parsed["error_rate_note"],
        "next_check": parsed["next_check"],
    }


# 2026-10-03 17:06:04 +0900
def apache_log_time(value: str) -> datetime:
    # 예: 16/Aug/2026:09:21:49 +0900
    # SQLite ORDER BY time 은 이 문자열을 글자순으로 본다.
    # 월이 Aug, Sep 같은 영문이라 달력 순서와 어긋날 수 있다.
    return datetime.strptime(value, "%d/%b/%Y:%H:%M:%S %z")


# 2026-10-03 16:41:51 +0900
# 5. 4xx/5xx 샘플 10~20줄로 원인 후보를 설명
# http://127.0.0.1:8000/api/v1/logs/errors
# /summary 는 상태 코드 건수만 본다. 로그 줄은 이 경로에만 넣는다.
@app.get("/api/v1/logs/errors")
def explain_error_logs(
    limit: int = Query(15, ge=10, le=20, description="가져올 4xx/5xx 샘플 줄 수"),
):
    conn = get_db_connection()
    cursor = conn.cursor()

    # 2026-10-03 17:06:04 +0900
    # time 은 최근 줄을 고를 때만 쓴다. 프롬프트에는 method, path, status, ip 만 넣는다.
    # 벡터DB 없이, 에러 로그 전체를 시각 내림차순으로 자른 것이 이 단계의 RAG 다.
    cursor.execute(
        "SELECT time, method, path, status, ip FROM logs WHERE status >= 400"
    )
    rows = cursor.fetchall()
    conn.close()

    ordered = sorted(
        (dict(row) for row in rows),
        key=lambda row: apache_log_time(row["time"]),
        reverse=True,
    )
    samples = [
        {
            "method": row["method"],
            "path": row["path"],
            "status": row["status"],
            "ip": row["ip"],
        }
        for row in ordered[:limit]
    ]
    # 샘플이 없으면 모델에 묻지 않는다. 빈 프롬프트는 없는 에러를 만들어 낸다.
    if not samples:
        return {
            "model": OLLAMA_MODEL,
            "order": "time_desc",
            "sample_size": 0,
            "samples": [],
            "explanation": "status가 400 이상인 로그가 없습니다.",
        }

    # 가이드의 기능 B. 문장은 이 줄에서 읽을 수 있는 가설이지, 확정된 원인이 아니다.
    prompt = (
        "다음은 status가 400 이상인 웹 액세스 로그 중 최근 샘플이다.\n"
        "각 줄은 method, path, status, ip 만 있다.\n"
        f"{samples}\n"
        "이 줄에 적힌 값만 보고 한국어로 가능한 원인 후보를 짧게 설명해라. "
        "샘플에 없는 경로, 상태 코드, 건수는 만들지 마라. "
        "원인은 확정이 아니라 이 줄에서 읽을 수 있는 가설이다."
    )
    explanation = ask_ollama(prompt)

    return {
        "model": OLLAMA_MODEL,
        "order": "time_desc",
        "sample_size": len(samples),
        "samples": samples,
        "explanation": explanation,
    }


# 2026-12-05 15:38:00 +0900
# 10주차 5단계 TODO 뼈대. ian 이 A1~A6 을 채운다. 다 채우면 api/test_anomaly.py 가 통과해야 한다.
# 분 단위 이상 탐지. MLflow 레지스트리의 log-anomaly@champion 으로 DB 의 마지막 N분을 채점한다.
# 피처는 학습과 같은 ml/features.py 로 만든다 (training-serving skew 방지). 루트를 sys.path 에 넣어 ml 패키지를 찾는다.
import sys
if BASE_DIR not in sys.path:
    sys.path.append(BASE_DIR)
from ml.features import FEATURE_COLUMNS, load_features  # noqa: E402

ANOMALY_DB_PATH = os.environ.get("ANOMALY_DB_PATH", os.path.join(BASE_DIR, "ml", "data", "train_logs.db"))
MLFLOW_TRACKING_URI = os.environ.get("MLFLOW_TRACKING_URI", "http://localhost:5001")
ANOMALY_MODEL_NAME = "log-anomaly"
ANOMALY_MODEL_ALIAS = "champion"
# MLflow 클라이언트는 실패하면 기본 7번까지 지수 백오프로 재시도해서 몇 분씩 멈춘다. 서빙에서는 바로 503 을 내도록 줄인다.
os.environ.setdefault("MLFLOW_HTTP_REQUEST_MAX_RETRIES", "0")
os.environ.setdefault("MLFLOW_HTTP_REQUEST_TIMEOUT", "5")

# 한 번 받은 모델을 프로세스 안에 둔다. {"model": ..., "version": "1"}. champion 을 바꾸면 API 를 재시작한다.
_model_cache: dict = {}


class ModelUnavailable(Exception):
    """MLflow 에 닿지 않거나 champion 이 없어서 모델을 못 받은 경우."""


def get_anomaly_model():
    """(모델, 버전 문자열) 을 돌려준다. 실패하면 ModelUnavailable."""
    # TODO A1: 캐시에 있으면 그대로 돌려준다.
    # TODO A2: mlflow 는 무거워서 함수 안에서 import 한다 (다른 API 는 mlflow 없이도 뜬다).
    #   - MlflowClient(MLFLOW_TRACKING_URI).get_model_version_by_alias(이름, alias) 로 champion 의 버전을 찾고
    #   - mlflow.set_tracking_uri(...) 후 mlflow.pyfunc.load_model(f"models:/{이름}/{버전}") 으로 받는다
    #     (alias 로 바로 받지 않고 버전을 먼저 정하면, 응답에 적는 버전과 실제 모델이 어긋나지 않는다)
    #   - 어떤 예외든 잡아서 raise ModelUnavailable(...) from e
    #   - 성공하면 _model_cache 에 model, version(문자열) 을 넣고 (model, version) 을 돌려준다
    if _model_cache:
        return _model_cache["model"], _model_cache["version"]
    try:
        import mlflow
        from mlflow.tracking import MlflowClient

        client = MlflowClient(MLFLOW_TRACKING_URI)
        model_version_info = client.get_model_version_by_alias(ANOMALY_MODEL_NAME, ANOMALY_MODEL_ALIAS)
        # 2026-12-05 15:49:30 +0900
        # 리뷰: 응답의 version 이 항상 문자열이 되도록 str 로 맞춘다.
        version = str(model_version_info.version)
        mlflow.set_tracking_uri(MLFLOW_TRACKING_URI)
        model = mlflow.pyfunc.load_model(f"models:/{ANOMALY_MODEL_NAME}/{version}")
        _model_cache["model"] = model
        _model_cache["version"] = version
        return model, version
    except Exception as e:
        raise ModelUnavailable(f"모델 {ANOMALY_MODEL_NAME}@{ANOMALY_MODEL_ALIAS} 을 가져오지 못했습니다: {e}") from e


@app.get("/api/v1/logs/anomaly")
def detect_anomaly(minutes: int = Query(60, ge=1, le=1440, description="DB 의 마지막 몇 분을 채점할지")):
    # TODO A3: get_anomaly_model() 이 ModelUnavailable 을 내면 HTTPException(status_code=503, detail=...)
    # TODO A4: DB 가 없으면 404. 있으면 load_features 로 피처 표를 만들고 .tail(minutes) 로 마지막 N분만 남긴다.
    #   - "최근" 은 지금 시각이 아니라 DB 안의 마지막 분이다 (로그가 과거 데이터라서)
    # TODO A5: FEATURE_COLUMNS 순서로 열을 꺼내 .astype(float) 후 predict. -1 이 이상, 1 이 정상.
    #   - 모델 signature 가 float 이라 int 가 들어가면 MLflow 가 거부한다
    # TODO A6: 분마다 {"minute", "is_anomaly"(bool), 피처 5개} 를 만들고 아래 형태로 돌려준다.
    #   {"model": "log-anomaly", "version": version, "minutes": 분 수, "anomaly_count": 이상 분 수, "results": [...]}
    try:
        model, version = get_anomaly_model()
    except ModelUnavailable as e:
        raise HTTPException(status_code=503, detail=str(e))
    if not os.path.exists(ANOMALY_DB_PATH):
        raise HTTPException(status_code=404, detail=f"DB 파일을 찾을 수 없습니다: {ANOMALY_DB_PATH}")
    features = load_features(ANOMALY_DB_PATH).tail(minutes)
    X = features[FEATURE_COLUMNS].astype(float)
    predictions = model.predict(X)
    results = []
    for minute, is_anomaly, row in zip(features.index, predictions, X.itertuples(index=False)):
        result = {
            "minute": minute,
            "is_anomaly": bool(is_anomaly == -1),
        }
        result.update({col: float(val) for col, val in zip(FEATURE_COLUMNS, row)})
        results.append(result)
    anomaly_count = sum(1 for r in results if r["is_anomaly"])
    return {
        "model": ANOMALY_MODEL_NAME,
        "version": version,
        "minutes": len(results),
        "anomaly_count": anomaly_count,
        "results": results,
    }