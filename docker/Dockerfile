# 2026-12-03 23:15:16 +0900
# 로컬 .venv(uv, Python 3.14)와 같은 버전으로 맞춘다.
FROM python:3.14-slim

WORKDIR /app

# 빌드 컨텍스트(루트) 기준으로 api/ 폴더의 requirements.txt 파일을 복사
COPY api/requirements.txt . 
RUN pip install --no-cache-dir -r requirements.txt

# 빌드 컨텍스트(루트) 기준으로 api/와 etl/ 폴더 복사
COPY api/ ./api
COPY etl/ ./etl

# 2026-10-03 17:38:47 +0900
# 컨테이너 안에서는 항상 이 경로의 SQLite를 사용
ENV DB_PATH=/app/etl/logs.db
ENV PYTHONPATH=/app

EXPOSE 8000

# 실행 경로 설정
CMD ["uvicorn", "api.log_db_to_api:app", "--host", "0.0.0.0", "--port", "8000"]
