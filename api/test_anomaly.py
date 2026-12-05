# 2026-12-05 15:38:00 +0900
# 10주차 5단계: /anomaly 테스트. MLflow 없이 가짜 모델과 임시 DB 로 돈다.
import sqlite3

import numpy as np
import pytest
from fastapi.testclient import TestClient

import log_db_to_api as api

client = TestClient(api.app)


class FakeModel:
    """ratio_5xx 가 0.5 넘는 분만 이상(-1). 입력이 float 인지도 확인한다 (진짜 모델 signature 와 같은 조건)."""

    def predict(self, X):
        assert list(X.columns) == api.FEATURE_COLUMNS
        assert all(dtype == float for dtype in X.dtypes)
        return np.where(X["ratio_5xx"] > 0.5, -1, 1)


@pytest.fixture
def anomaly_db(tmp_path, monkeypatch):
    """3분짜리 logs: 00분·01분 정상(200), 02분 500 폭주."""
    db = tmp_path / "logs.db"
    rows = [(f"01/Nov/2026:00:0{m}:{s:02d} +0900", f"10.0.0.{s}", status, 100)
            for m, status in [(0, 200), (1, 200), (2, 500)] for s in range(5)]
    with sqlite3.connect(db) as conn:
        conn.execute("CREATE TABLE logs (time TEXT, ip TEXT, status INTEGER, size INTEGER)")
        conn.executemany("INSERT INTO logs VALUES (?, ?, ?, ?)", rows)
    monkeypatch.setattr(api, "ANOMALY_DB_PATH", str(db))
    return db


def test_anomaly_with_fake_model(anomaly_db, monkeypatch):
    monkeypatch.setattr(api, "get_anomaly_model", lambda: (FakeModel(), "test"))
    res = client.get("/api/v1/logs/anomaly?minutes=2")
    assert res.status_code == 200
    body = res.json()
    assert body["version"] == "test"
    assert body["minutes"] == 2                      # 마지막 2분만
    assert body["anomaly_count"] == 1
    assert [r["minute"] for r in body["results"]] == ["2026-11-01 00:01", "2026-11-01 00:02"]
    assert [r["is_anomaly"] for r in body["results"]] == [False, True]
    assert body["results"][1]["ratio_5xx"] == 1.0


def test_anomaly_503_when_mlflow_down(anomaly_db, monkeypatch):
    # 아무도 안 듣는 포트. 캐시를 비워 진짜 get_anomaly_model 이 MLflow 에 붙어 보게 한다.
    monkeypatch.setattr(api, "MLFLOW_TRACKING_URI", "http://127.0.0.1:9")
    monkeypatch.setattr(api, "_model_cache", {})
    res = client.get("/api/v1/logs/anomaly")
    assert res.status_code == 503
