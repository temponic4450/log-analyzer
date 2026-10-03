import logging
import pandas as pd
from pathlib import Path
from etl import ETLModule

# 2026-10-03 17:38:47 +0900
# 샘플 로그는 tests/fixtures, SQLite는 이 폴더(etl/)의 logs.db
HERE = Path(__file__).resolve().parent
log_path = HERE.parent / "tests" / "fixtures" / "test_access.log"
db_path = HERE / "logs.db"

etl = ETLModule(log_path, db_path)

list_logs = etl.extract()

df_logs = etl.transform(list_logs)

print(df_logs)

etl.load()

