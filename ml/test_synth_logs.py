# 2026-12-05 14:26:18 +0900
# 합성 로그 생성기 테스트: 라벨 수·이상 구간·ETL 파싱 결과가 맞는지 작게(0.2일) 확인
import datetime as dt
import sqlite3
import subprocess
import sys
from pathlib import Path

import synth_logs

KST = dt.timezone(dt.timedelta(hours=9))
START = dt.datetime(2026, 11, 1, tzinfo=KST)


def test_generate_labels_and_anomalies():
    lines, labels = synth_logs.generate(days=0.2, seed=1, anomaly_ratio=0.1, start=START)
    assert len(labels) == 288                      # 0.2일 = 288분, 분마다 라벨 1개
    assert labels["minute"].is_unique
    assert labels["is_anomaly"].sum() > 0          # 이상 구간이 실제로 들어갔다
    assert set(labels["kind"]) <= {"normal", *synth_logs.ANOMALY_KINDS}
    assert len(lines) > 0


def test_same_seed_same_data():
    a, _ = synth_logs.generate(days=0.05, seed=7, anomaly_ratio=0.1, start=START)
    b, _ = synth_logs.generate(days=0.05, seed=7, anomaly_ratio=0.1, start=START)
    assert a == b


def test_cli_writes_db(tmp_path: Path):
    script = Path(synth_logs.__file__)
    subprocess.run([sys.executable, str(script), "--days", "0.05", "--out", str(tmp_path)], check=True)
    with sqlite3.connect(tmp_path / "train_logs.db") as conn:
        n_lines = len((tmp_path / "synth_access.log").read_text().splitlines())
        # 모든 줄이 기존 LogParser 로 파싱돼 logs 테이블에 들어갔다
        assert conn.execute("SELECT COUNT(*) FROM logs").fetchone()[0] == n_lines
        assert conn.execute("SELECT COUNT(*) FROM labels").fetchone()[0] == 72
