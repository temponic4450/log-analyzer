# 2026-12-05 14:51:30 +0900
# train.py 채점용 테스트 (T1~T3). MLflow 서버 없이 돈다. T4~T6 은 실제 실행으로 확인한다.
import numpy as np
import pandas as pd
import pytest
from sklearn.ensemble import IsolationForest

import train
from features import FEATURE_COLUMNS


@pytest.fixture
def feats() -> pd.DataFrame:
    """정상 90분 + 끝쪽에 error_burst 5분, scan_404 5분이 섞인 100분짜리 피처 표."""
    rng = np.random.default_rng(0)
    n = 100
    f = pd.DataFrame({
        "req_count": rng.normal(30, 3, n),
        "ratio_4xx": rng.uniform(0, 0.02, n),
        "ratio_5xx": rng.uniform(0, 0.02, n),
        "unique_ips": rng.normal(25, 2, n),
        "avg_size": rng.normal(4000, 200, n),
    }, index=pd.Index([f"2026-11-01 00:{i:02d}" if i < 60 else f"2026-11-01 01:{i-60:02d}" for i in range(n)], name="minute"))
    f["is_anomaly"] = 0
    f["kind"] = "normal"
    burst, scan = f.index[80:85], f.index[90:95]
    f.loc[burst, "ratio_5xx"] = 0.6
    f.loc[scan, ["ratio_4xx", "req_count"]] = [0.8, 120]
    f.loc[burst.union(scan), "is_anomaly"] = 1
    f.loc[burst, "kind"] = "error_burst"
    f.loc[scan, "kind"] = "scan_404"
    return f


def test_split_by_time(feats: pd.DataFrame):
    tr, te = train.split_by_time(feats, 0.3)
    assert len(tr) == 70 and len(te) == 30
    assert tr.index.max() < te.index.min()              # 섞지 않고 앞/뒤로만 나눈다
    assert list(tr.index) == list(feats.index[:70])


def test_evaluate(feats: pd.DataFrame):
    X, y, kind = feats[FEATURE_COLUMNS], feats["is_anomaly"], feats["kind"]
    model = IsolationForest(contamination=0.1, random_state=0).fit(X)
    m = train.evaluate(model, X, y, kind)

    assert set(m) == {"recall", "precision", "f1", "recall_error_burst", "recall_scan_404"}
    assert all(isinstance(v, float) for v in m.values())
    assert m["recall"] >= 0.9                           # 이 정도로 튀는 이상은 거의 다 잡아야 한다

    # 손으로 다시 계산한 값과 같은지
    pred = (model.predict(X) == -1).astype(int)
    tp = int(((pred == 1) & (y == 1)).sum())
    assert m["recall"] == pytest.approx(tp / int(y.sum()))
    assert m["precision"] == pytest.approx(tp / int(pred.sum()))
    assert m["recall_scan_404"] == pytest.approx(pred[(kind == "scan_404").to_numpy()].mean())


def test_evaluate_nothing_flagged(feats: pd.DataFrame):
    """모델이 아무것도 이상이라 하지 않아도 에러 없이 0 이 나와야 한다 (zero_division=0)."""
    class AllNormal:
        def predict(self, X):
            return np.ones(len(X), dtype=int)

    m = train.evaluate(AllNormal(), feats[FEATURE_COLUMNS], feats["is_anomaly"], feats["kind"])
    assert m["recall"] == 0 and m["precision"] == 0 and m["f1"] == 0


def test_make_reference_bins(feats: pd.DataFrame):
    X = feats[FEATURE_COLUMNS]
    bins = train.make_reference_bins(X)

    assert list(bins) == FEATURE_COLUMNS
    for c, b in bins.items():
        assert isinstance(b["edges"], list) and isinstance(b["ratios"], list)   # JSON 으로 저장할 수 있게
        assert len(b["ratios"]) == len(b["edges"]) - 1
        assert sum(b["ratios"]) == pytest.approx(1.0)
        assert b["edges"][0] == X[c].min() and b["edges"][-1] == X[c].max()
    assert len(bins["req_count"]["ratios"]) == train.N_BINS                     # 값이 고르게 퍼진 피처는 10구간


def test_make_reference_bins_duplicate_edges():
    """대부분 0 인 피처(평소의 ratio_5xx 처럼)는 경계가 겹친다. 중복이 지워져야 한다."""
    X = pd.DataFrame({c: [0.0] * 95 + [0.1, 0.2, 0.3, 0.4, 0.5] for c in FEATURE_COLUMNS})
    b = train.make_reference_bins(X)["ratio_5xx"]
    assert b["edges"] == sorted(set(b["edges"]))
    assert sum(b["ratios"]) == pytest.approx(1.0)
