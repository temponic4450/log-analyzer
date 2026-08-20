import logging
import pandas as pd
from etl import ETLModule


log_path = "test_access.log"
db_path = "logs.db"

etl = ETLModule(log_path, db_path)

list_logs = etl.extract()

df_logs = etl.transform(list_logs)

print(df_logs)

etl.load()

