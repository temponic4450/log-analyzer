# 2026-12-05 14:38:12 +0900
# features.py 채점용 테스트. 손으로 계산할 수 있는 작은 로그 6줄 + 합성 DB 로 확인한다.
import sqlite3
from pathlib import Path

import pandas as pd
import pytest

import features
import synth_logs

# 3개 분(09:00, 09:01, 09:03). 09:02 에는 로그가 없다
ROWS = [
    # time,                           ip,         status, size
    ("16/Aug/2026:09:00:05 +0900", "1.1.1.1", 200, 100.0),
    ("16/Aug/2026:09:00:40 +0900", "1.1.1.1", 404, 300.0),
    ("16/Aug/2026:09:00:59 +0900", "2.2.2.2", 500, None),   # size "-" → NULL
    ("16/Aug/2026:09:01:00 +0900", "3.3.3.3", 503, 50.0),
    ("16/Aug/2026:09:01:30 +0900", "3.3.3.3", 200, 150.0),
    ("16/Aug/2026:09:03:10 +0900", "4.4.4.4", 304, None),   # 이 분은 size 가 전부 NULL
]


@pytest.fixture
def small_df() -> pd.DataFrame:
    return pd.DataFrame(ROWS, columns=["time", "ip", "status", "size"])


@pytest.fixture
def small_db(tmp_path: Path, small_df: pd.DataFrame) -> Path:
    db = tmp_path / "small.db"
    with sqlite3.connect(db) as conn:
        small_df.to_sql("logs", conn, index=False)
    return db


def test_load_logs(small_db: Path):
    df = features.load_logs(small_db)
    assert len(df) == 6
    assert {"time", "ip", "status", "size"} <= set(df.columns)


def test_add_minute(small_df: pd.DataFrame):
    out = features.add_minute(small_df)
    assert list(out["minute"]) == ["2026-08-16 09:00"] * 3 + ["2026-08-16 09:01"] * 2 + ["2026-08-16 09:03"]
    assert "minute" not in small_df.columns            # 원본은 그대로
    # 2026-12-05 14:49:27 +0900
    # time 열도 원본은 문자열 그대로여야 한다 (호출한 쪽 df 를 몰래 바꾸면 안 됨)
    assert small_df["time"].tolist() == [r[0] for r in ROWS]


def test_build_features_values(small_df: pd.DataFrame):
    f = features.build_features(small_df)
    assert f.index.name == "minute"
    assert list(f.index) == ["2026-08-16 09:00", "2026-08-16 09:01", "2026-08-16 09:03"]  # 빈 09:02 는 없음
    assert list(f.columns) == features.FEATURE_COLUMNS

    m0 = f.loc["2026-08-16 09:00"]
    assert m0["req_count"] == 3
    assert m0["ratio_4xx"] == pytest.approx(1 / 3)
    assert m0["ratio_5xx"] == pytest.approx(1 / 3)
    assert m0["unique_ips"] == 2
    assert m0["avg_size"] == pytest.approx(200.0)      # (100 + 300) / 2, NULL 은 빠짐

    m1 = f.loc["2026-08-16 09:01"]
    assert m1["ratio_5xx"] == pytest.approx(0.5)
    assert m1["unique_ips"] == 1

    assert f.loc["2026-08-16 09:03", "avg_size"] == 0  # 전부 NULL → 0
    assert (f.dtypes == float).all()


def test_load_features_with_labels(tmp_path: Path):
    """합성 DB(0.5일)에서 라벨이 붙고, 이상 종류마다 맞는 피처가 튀는지."""
    import datetime as dt
    import subprocess
    import sys

    subprocess.run([sys.executable, str(Path(synth_logs.__file__)), "--days", "0.5",
                    "--anomaly-ratio", "0.1", "--seed", "3", "--out", str(tmp_path)], check=True)
    f = features.load_features(tmp_path / "train_logs.db", with_labels=True)

    assert len(f) == 720                                # 0.5일 = 720분, 매 분 요청이 있음
    assert f["is_anomaly"].notna().all()
    normal = f[f["kind"] == "normal"][features.FEATURE_COLUMNS].mean()
    for kind, col in [("error_burst", "ratio_5xx"), ("scan_404", "ratio_4xx"), ("traffic_spike", "req_count")]:
        part = f[f["kind"] == kind]
        if len(part):                                   # seed 에 따라 없는 종류가 있을 수 있다
            assert part[col].mean() > normal[col] * 3, kind
