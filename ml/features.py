# 2026-12-05 14:38:12 +0900
# 10주차 3단계 TODO 뼈대. ian 이 F1~F6 을 채운다. 다 채우면 ml/test_features.py 가 통과해야 한다.
"""logs 테이블을 "분 단위 피처" 표로 바꾸는 모듈.

이상 탐지 모델은 로그 한 줄이 아니라 "1분 동안 서버가 어땠나" 를 본다.
그래서 로그를 분 단위로 묶어 숫자 5개(피처)로 요약한다.

  minute (인덱스)     req_count  ratio_4xx  ratio_5xx  unique_ips  avg_size
  2026-11-01 00:00        14       0.0        0.0          13      4012.5
  2026-11-01 00:01        11       0.09       0.0          11      3870.1
  ...

- req_count  : 그 1분의 요청 수                     → traffic_spike, scan_404 에서 커진다
- ratio_4xx  : 400~499 상태코드 비율 (0~1)          → scan_404 에서 커진다
- ratio_5xx  : 500~599 상태코드 비율 (0~1)          → error_burst 에서 커진다
- unique_ips : 고유 IP 수
- avg_size   : 평균 응답 크기. size 가 "-"(NULL)인 행은 빼고 평균. 전부 NULL 이면 0

이 파일 하나를 학습(train.py), 서빙(/anomaly), 15주 드리프트(drift.py) 가 같이 쓴다.
피처 만드는 코드가 여러 곳에 흩어지면 학습 때와 서빙 때 계산이 달라지는 "training-serving skew" 가 생긴다.

사용 예 (루트에서):
  .venv/bin/python ml/features.py                       # ml/data/train_logs.db 로 표 미리보기
  .venv/bin/python ml/features.py etl/logs.db           # 실제 DB 로도 돌아가는지
"""
import sqlite3
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DB = ROOT / "ml" / "data" / "train_logs.db"

# 모델에 들어가는 피처 순서. train.py 와 /anomaly 가 이 목록 순서대로 열을 꺼낸다 (순서가 바뀌면 모델이 엉뚱한 값을 본다)
FEATURE_COLUMNS = ["req_count", "ratio_4xx", "ratio_5xx", "unique_ips", "avg_size"]

# Apache 시간 문자열 형식: 16/Aug/2026:09:00:00 +0900
APACHE_TIME_FORMAT = "%d/%b/%Y:%H:%M:%S %z"
# 분 키 형식. ml/synth_logs.py 가 만든 labels.minute 과 같아야 join 이 된다
MINUTE_FORMAT = "%Y-%m-%d %H:%M"


def load_logs(db_path: str | Path) -> pd.DataFrame:
    """SQLite 의 logs 테이블 전체를 DataFrame 으로 읽는다. 필요한 열(time, ip, status, size)만."""
    # TODO F1: sqlite3.connect 로 연결하고 pd.read_sql 로 읽는다.
    #   - SQL: SELECT time, ip, status, size FROM logs
    #   - with sqlite3.connect(db_path) as conn: 형태로 쓰면 연결을 잊고 안 닫는 일이 없다
    #     (주의: sqlite3 의 with 는 commit/rollback 만 하고 close 는 안 한다. 읽기만 하니 여기선 괜찮다)
    with sqlite3.connect(db_path) as conn:
        df = pd.read_sql("SELECT time, ip, status, size FROM logs", conn)
    return df    
    


def add_minute(df: pd.DataFrame) -> pd.DataFrame:
    """df 에 'minute' 열("YYYY-MM-DD HH:MM" 문자열)을 붙여 돌려준다. 원본 df 는 바꾸지 않는다."""
    # TODO F2: time 문자열 → datetime 으로 바꾼다.
    #   - pd.to_datetime(df["time"], format=APACHE_TIME_FORMAT)
    #   - format 을 주면 빠르고, 형식이 다른 줄이 섞이면 바로 에러가 나서 오히려 안전하다
    #   - "+0900" 이 들어 있어서 결과는 시간대가 붙은(tz-aware) datetime 이 된다. 한국 시각 그대로 유지된다
    
    # TODO F3: 초를 버리고 분 문자열로 만든다.
    #   - .dt.floor("min") 으로 초를 버리고 .dt.strftime(MINUTE_FORMAT)
    #     (strftime 만 써도 초가 안 나오지만, floor 를 거치면 "분으로 묶는다" 는 뜻이 코드에 드러난다)
    #   - 원본을 바꾸지 않도록 df.copy() 에 열을 추가하거나 df.assign(minute=...) 을 쓴다
    df = df.copy()
    df["time"] = pd.to_datetime(df["time"], format=APACHE_TIME_FORMAT)    
    df["minute"] = df["time"].dt.floor("min").dt.strftime(MINUTE_FORMAT)
    return df    


def build_features(df: pd.DataFrame) -> pd.DataFrame:
    """logs DataFrame(time, ip, status, size) → 분 단위 피처 표.

    반환: 인덱스 이름 'minute'(오름차순), 열은 FEATURE_COLUMNS 순서, 값은 모두 float.
    로그가 한 줄도 없는 분은 표에 없다 (빈 분을 0 으로 채우는 건 하지 않는다).
    """
    # TODO F4: add_minute 로 minute 열을 붙이고, 4xx/5xx 여부를 True/False 열로 만든다.
    #   - is_4xx = status.between(400, 499),  is_5xx = status.between(500, 599)
    #   - True/False 의 평균 = True 의 비율. 그래서 ratio 는 groupby 후 .mean() 한 번이면 된다
    #
    # TODO F5: minute 으로 groupby 해서 피처 5개를 한 번에 만든다. "named aggregation" 을 쓰면 깔끔하다:
    #     g.agg(req_count=("ip", "size"),          # size = 행 수 (NULL 포함)
    #           ratio_4xx=("is_4xx", "mean"),
    #           ...)
    #   - unique_ips 는 "nunique", avg_size 는 "mean" (mean 은 NULL 을 알아서 건너뛴다)
    #   - 그 분의 size 가 전부 NULL 이면 avg_size 가 NaN → .fillna(0)
    #   - 마지막에 열 순서를 FEATURE_COLUMNS 로 맞추고 .astype(float), .sort_index()
    added = add_minute(df)
    added["is_4xx"] = added["status"].between(400, 499)
    added["is_5xx"] = added["status"].between(500, 599)
    grouped = added.groupby("minute").agg(
        req_count=("ip", "size"),
        ratio_4xx=("is_4xx", "mean"),
        ratio_5xx=("is_5xx", "mean"),
        unique_ips=("ip", "nunique"),
        avg_size=("size", "mean")
    ).fillna(0)
    grouped = grouped[FEATURE_COLUMNS].astype(float).sort_index()
    return grouped


def load_features(db_path: str | Path = DEFAULT_DB, with_labels: bool = False) -> pd.DataFrame:
    """DB 하나에서 피처 표를 만든다. with_labels=True 면 labels 테이블의 is_anomaly, kind 열을 붙인다."""
    # TODO F6: load_logs → build_features.
    #   with_labels 가 True 면 labels 테이블(minute, is_anomaly, kind)을 읽어 minute 기준으로 join 한다.
    #   - labels 는 ml/synth_logs.py 가 만든 합성 DB 에만 있다. etl/logs.db 에는 없으니 with_labels=False 로만 쓴다
    #   - pd.read_sql(..., index_col="minute") 로 읽으면 바로 features.join(labels) 가 된다
    #   - 합성 데이터는 매 분 요청이 있어서 how="left" 로 붙이면 빠지는 라벨이 없다
    features = build_features(load_logs(db_path))
    if with_labels:
        with sqlite3.connect(db_path) as conn:
            labels = pd.read_sql("SELECT minute, is_anomaly, kind FROM labels", conn, index_col="minute")
        features = features.join(labels, how="left")
    return features


if __name__ == "__main__":
    db = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_DB
    labeled = db.resolve() == DEFAULT_DB.resolve()
    feats = load_features(db, with_labels=labeled)
    print(feats.head(10))
    print(f"\n{len(feats):,}분, 피처 {FEATURE_COLUMNS}")
    if labeled:
        # 라벨 종류별 평균: 이상 종류마다 어느 피처가 튀는지 눈으로 확인
        print(feats.groupby("kind")[FEATURE_COLUMNS].mean().round(3))
