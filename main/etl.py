import logging
import sqlite3
import sys
import os
import datetime as dt
import pandas as pd
from pathlib import Path
from typing import List, TypedDict
from parser import LogParser
from parser import ApacheCommonLogEntry

logger = logging.getLogger(__name__)


class ETLModule:
    """파싱된 로그를 DataFrame으로 변환하고 SQLite에 적재하는 ETL."""

    # __init__ : 인스턴스를 만들 때 자동으로 호출되는 생성자
    # self : 만들어진 객체 자신 (항상 첫번째 인자)
    # log_path : Extract 대상 로그 파일 경로 (문자열 혹은 Path)
    # db_path : Load 대상 SQLite 파일 경로. 안 넘기면 기본값 "logs.db"
    # parser : LogParser이거나 None. 안 넘기면 기본 LogParser를 사용
    # -> None : 이 함수는 값을 반환하지 않음
    def __init__(self, log_path: str | Path, db_path: str | Path = "logs.db", parser: LogParser | None = None ) -> None:
        # Path(...) : 문자열/Path를 경로 객체로 통일
        # self._log_path : 외부에서 직접 쓰지 말고 내부용 (Extract 입력)
        self._log_path = Path(log_path)
        # self._db_path : SQLite 저장 위치 (Load 출력)
        self._db_path = Path(db_path)
        # parser가 있으면 그걸 쓰고, 없으면 LogParser()를 새로 만듦
        self._parser = parser or LogParser()
        # Transform 결과는 아직 없음. 이후 메서드에서 DataFrame을 채움
        self._df: pd.DataFrame | None = None
        
    def extract(self) -> List[ApacheCommonLogEntry]:
        """Extract 단계 : 로그 파일을 읽어서 파싱된 로그 목록 반환."""
        return  self._parser.parse_file(self._log_path)
        
    def transform(self, logs: List[ApacheCommonLogEntry]) -> pd.DataFrame:
        """Transform 단계 : 파싱된 로그 목록을 DataFrame으로 변환."""
        # 파싱된 로그 목록을 DataFrame으로 변환
        self._df = pd.DataFrame(logs)
        return self._df
    
    def load(self) -> None:
        """Load 단계 : DataFrame을 SQLite에 적재."""
        # SQLite 데이터베이스 연결
        conn = sqlite3.connect(self._db_path) # sqlite3.connect(파일경로) : SQLite 데이터베이스 연결
        # DataFrame을 SQLite에 적재
        self._df.to_sql("logs", conn, if_exists="replace", index=False) # to_sql(테이블명, 연결, if_exists="replace", index=False) : DataFrame을 SQLite에 적재
        # 연결 닫기
        conn.close()