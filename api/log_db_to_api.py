from fastapi import FastAPI, HTTPException, Query
import sqlite3
from typing import List, Optional
import os
from pathlib import Path

app = FastAPI(title="AI Log Analyzer API")

# 1. 현재 파일(log_db_to_api.py)이 있는 api/ 폴더의 절대 경로
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))

# 2. 프로젝트 최상위 루트(log-analyzer/) 절대 경로 (api/ 의 부모 폴더)
BASE_DIR = os.path.dirname(CURRENT_DIR)

# 3. logs.db 파일의 절대 경로 지정 (.../log-analyzer/src/logs.db)
DB_PATH = os.environ.get("DB_PATH", os.path.join(BASE_DIR, "src", "logs.db"))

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
    
    
    
    
            