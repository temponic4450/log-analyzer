from fastapi import FastAPI
from pydantic import BaseModel

# typing : 타입 힌트를 더 정밀하게 적기 위한 표준 라이브러리
# Optional[int] 는 "int 이거나 None" 이라는 뜻. Union[int, None] 과 같다.
# (Python 3.10+ 에서는 int | None 으로도 쓸 수 있다)
from typing import Optional

# 1. FastAPI app instance 생성
app = FastAPI(
    title = "AI  Log Analysis API",
    description = "AI 로그 분석 API",
    version="0.1.0"
    )

# dummy data
fake_logs = [
    {"id":1 , "ip":"192.168.1.1", "status":200, "path":"/api/v1/logs"},
    {"id":2 , "ip":"192.168.1.2", "status":200, "path":"/api/v1/logs"},
    {"id":3 , "ip":"192.168.1.3", "status":500, "path":"/api/v1/logs"}
]

# basic root endpoint
@app.get("/")
def read_root():
    return{"message":"hello, world!"}

# http://127.0.0.1:8000/logs 
# http://127.0.0.1:8000/logs?status_code=200
# http://127.0.0.1:8000/logs?status_code=500
@app.get("/logs")
# status_code: Optional[int] = None
#   Optional[int] : 값이 오면 int, 안 오면 None. FastAPI가 쿼리 문자열을 int로 변환/검증
#   = None        : 쿼리를 안 붙여도 됨 (필수 파라미터가 아님)
#   함수 인자로 받으면 FastAPI가 ?status_code=200 을 자동으로 이 변수에 넣어 준다
def get_logs(status_code: Optional[int] = None):
    # status_code 쿼리 파라미터가 들어온 경우 필터링
    if status_code:
        filtered_logs = [log for log in fake_logs if log["status"] == status_code]
        return {"total":len(filtered_logs), "logs":filtered_logs}
    
    return {"total":len(fake_logs), "logs":fake_logs}