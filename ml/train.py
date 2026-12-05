# 2026-12-05 14:51:30 +0900
# 10주차 4단계 TODO 뼈대. ian 이 T1~T6 을 채운다. T1~T3 은 ml/test_train.py 가 채점하고,
# T4~T6(MLflow) 은 실제로 돌려서 MLflow 화면(http://localhost:5001)에서 확인한다.
"""분 단위 피처로 IsolationForest 를 학습하고 MLflow 에 기록·등록하는 스크립트.

흐름
  1) features.load_features(..., with_labels=True) 로 피처 + 정답 라벨을 읽는다
  2) 시간 순서로 앞 70% 는 학습, 뒤 30% 는 평가로 나눈다            (T1)
  3) IsolationForest 를 학습 구간 피처만으로 학습한다 (라벨은 안 씀)  (main 에 있음)
  4) 평가 구간에서 "이상이라고 맞힌 비율(recall)" 등을 잰다          (T2)
  5) 학습 구간의 정상 분으로 피처별 기준 분포(reference_bins)를 만든다 (T3)
  6) MLflow 에 params / metrics / reference_bins.json / 모델을 남기고  (T4, T5)
     모델 레지스트리 log-anomaly 에 새 버전으로 등록한다
  7) recall 이 기준(--min-recall) 이상일 때만 alias champion 을 새 버전에 붙인다 (T6)
     /anomaly API 는 "models:/log-anomaly@champion" 만 읽으니, 이게 곧 배포다

왜 IsolationForest 인가
  - 라벨 없이(비지도) "다른 점들과 쉽게 떨어지는 점" 을 이상으로 본다. 실제 운영 로그엔 정답이 없다.
  - 정답 라벨은 합성 데이터에만 있고, 여기선 "모델이 쓸 만한가" 를 재는 데만 쓴다.

실행 (루트에서, MLflow 가 떠 있어야 함: docker compose -f docker/docker-compose.yml up -d mlflow):
  .venv/bin/python ml/synth_logs.py               # 학습 DB 가 없으면 먼저
  .venv/bin/python ml/train.py
  .venv/bin/python ml/train.py --contamination 0.05 --n-estimators 300
"""
import argparse
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.metrics import f1_score, precision_score, recall_score

sys.path.insert(0, str(Path(__file__).resolve().parent))
from features import DEFAULT_DB, FEATURE_COLUMNS, load_features  # noqa: E402

# Mac 에서 돌릴 때 기본값. 컨테이너 안이면 MLFLOW_TRACKING_URI=http://mlflow:5000 이 들어 있다
DEFAULT_TRACKING_URI = "http://localhost:5001"
EXPERIMENT_NAME = "log-anomaly"
MODEL_NAME = "log-anomaly"          # 모델 레지스트리 이름. /anomaly 가 이 이름으로 찾는다
CHAMPION_ALIAS = "champion"         # "지금 서빙할 버전" 표시
N_BINS = 10                         # reference_bins 의 피처당 구간 수

# MLflow 3.x 는 sklearn 모델을 skops 형식으로 저장한다. skops 는 "믿어도 되는 타입" 목록에 없는 객체를
# 불러오기를 거부하는데(pickle 처럼 임의 코드가 실행되는 걸 막으려고), IsolationForest 안의 결정 트리
# 객체(sklearn.tree._tree.Tree)가 기본 목록에 없다. 저장할 때 이 목록을 같이 넘겨야 log_model 이 성공한다.
SKOPS_TRUSTED_TYPES = ["sklearn.tree._tree.Tree"]


def split_by_time(f: pd.DataFrame, test_ratio: float) -> tuple[pd.DataFrame, pd.DataFrame]:
    """minute 오름차순인 피처 표를 앞(학습) / 뒤(평가) 로 나눈다. 섞지 않는다."""
    # TODO T1: 앞쪽 (1 - test_ratio) 만큼은 train, 나머지는 test.
    #   - n_train = int(len(f) * (1 - test_ratio)) 하고 f.iloc[:n_train], f.iloc[n_train:]
    #   - 왜 random split(train_test_split) 이 아닌가: 시계열은 "과거로 학습해 미래를 맞히는" 게 실제 상황이다.
    #     섞으면 같은 이상 구간의 앞뒤 분이 학습/평가에 갈라져 들어가 점수가 부풀려진다 (data leakage).
    n_train = int(len(f) * (1 - test_ratio))
    return f.iloc[:n_train], f.iloc[n_train:]
    raise NotImplementedError("T1")
    

def evaluate(model: IsolationForest, X: pd.DataFrame, y: pd.Series, kind: pd.Series) -> dict[str, float]:
    """평가 지표 dict 를 돌려준다.

    반환 키: recall, precision, f1, 그리고 이상 종류마다 recall_<kind> (예: recall_error_burst).
    kind 에 없는 종류는 키도 없다. "normal" 은 이상이 아니니 recall_normal 은 만들지 않는다.
    """
    # TODO T2-a: model.predict(X) 는 정상 1, 이상 -1 을 돌려준다. 라벨(is_anomaly)과 맞추려면 이상=1, 정상=0 으로 바꾼다.
    #   - pred = (model.predict(X) == -1).astype(int)
    #
    # TODO T2-b: sklearn.metrics 로 세 지표를 만든다. 값은 float 로.
    #   - recall    = 실제 이상 분 중 모델이 잡아낸 비율  → 이 프로젝트의 핵심 지표 (놓치면 장애를 못 본다)
    #   - precision = 모델이 이상이라 한 분 중 진짜 이상 비율 → 낮으면 오탐 알람이 많다
    #   - f1        = 둘의 조화평균
    #   - precision_score, f1_score 에는 zero_division=0 을 준다 (이상이라고 한 게 0개면 경고 대신 0)
    #
    # TODO T2-c: 이상 종류별 recall. 어떤 종류를 잘 못 잡는지 보여서 피처를 고칠 때 근거가 된다.
    #   - for k in sorted(set(kind) - {"normal"}):  mask = (kind == k).to_numpy()
    #   - 그 종류는 전부 이상이니 recall_<k> = pred[mask].mean()
    pred = (model.predict(X) == -1).astype(int)
    recall = recall_score(y, pred)
    precision = precision_score(y, pred, zero_division=0)
    f1 = f1_score(y, pred, zero_division=0)
    metrics = {"recall": recall, "precision": precision, "f1": f1}
    for k in sorted(set(kind) - {"normal"}):
        mask = (kind == k).to_numpy()
        metrics[f"recall_{k}"] = pred[mask].mean()
    return metrics
    raise NotImplementedError("T2")        
    


def make_reference_bins(X: pd.DataFrame, n_bins: int = N_BINS) -> dict:
    """피처마다 "평소 분포" 를 구간 경계(edges) + 구간별 비율(ratios) 로 요약한다.

    반환 예: {"req_count": {"edges": [3.0, 12.0, ..., 81.0], "ratios": [0.1, 0.1, ...]}, ...}
    15주차 drift.py 가 서빙 중 들어온 피처를 같은 edges 로 나눠서 비율을 비교한다 (PSI).
    모델과 같은 run 에 남겨야 "이 모델이 학습한 분포" 가 무엇이었는지 나중에도 알 수 있다.
    """
    # TODO T3: FEATURE_COLUMNS 순서로 피처마다
    #   - edges  = np.quantile(X[c], np.linspace(0, 1, n_bins + 1))  → 각 구간에 데이터가 10%씩 들어가는 경계 11개
    #   - edges  = np.unique(edges)    → ratio_5xx 처럼 대부분 0 인 피처는 경계가 겹친다. 중복을 지워야 histogram 이 된다
    #   - counts, _ = np.histogram(X[c], bins=edges)
    #   - ratios = counts / counts.sum()
    #   - JSON 으로 저장되니 numpy 배열은 .tolist() 로 바꿔 넣는다
    bins = {}
    for c in FEATURE_COLUMNS:
        edges = np.quantile(X[c], np.linspace(0, 1, n_bins + 1))
        edges = np.unique(edges)
        counts, _ = np.histogram(X[c], bins=edges)
        ratios = counts / counts.sum()
        bins[c] = {"edges": edges.tolist(), "ratios": ratios.tolist()}
    return bins        
    raise NotImplementedError("T3")



def log_to_mlflow(model: IsolationForest, params: dict, metrics: dict, bins: dict,
                  X_example: pd.DataFrame, tracking_uri: str) -> str:
    """run 하나에 전부 기록하고 모델을 레지스트리에 등록한다. 새로 생긴 모델 버전(문자열)을 돌려준다."""
    import mlflow
    import mlflow.sklearn
    from mlflow.models import infer_signature

    # TODO T4: 어디에, 어느 실험에 기록할지 정한다.
    #   - mlflow.set_tracking_uri(tracking_uri)
    #   - mlflow.set_experiment(EXPERIMENT_NAME)   → 없으면 만들어 준다
    #
    # TODO T5: with mlflow.start_run() as run: 안에서
    #   - mlflow.log_params(params)
    #   - mlflow.log_metrics(metrics)
    #   - mlflow.log_dict(bins, "reference_bins.json")       → run 의 Artifacts 탭에 파일로 보인다
    #   - signature = infer_signature(X_example, model.predict(X_example))
    #       입력 열 이름·타입을 모델과 같이 저장한다. 서빙 때 열이 빠지거나 타입이 다르면 MLflow 가 막아 준다
    #   - info = mlflow.sklearn.log_model(
    #         model, name="model",
    #         registered_model_name=MODEL_NAME,              → 저장과 동시에 레지스트리에 새 버전 등록
    #         signature=signature, input_example=X_example,
    #         skops_trusted_types=SKOPS_TRUSTED_TYPES)
    #   - 새 버전 번호는 info.registered_model_version 에 있다. str(...) 로 돌려준다
    #   - print 로 run.info.run_id 와 버전을 찍어 두면 화면에서 찾기 쉽다
    mlflow.set_tracking_uri(tracking_uri)
    mlflow.set_experiment(EXPERIMENT_NAME)
    with mlflow.start_run() as run:
        mlflow.log_params(params)
        mlflow.log_metrics(metrics)
        mlflow.log_dict(bins, "reference_bins.json")
        signature = infer_signature(X_example, model.predict(X_example))
        info = mlflow.sklearn.log_model(
            model, name="model",
            registered_model_name=MODEL_NAME,
            signature=signature, input_example=X_example,
            skops_trusted_types=SKOPS_TRUSTED_TYPES)
        print(f"MLflow run_id={run.info.run_id}, version={info.registered_model_version}")
        
    return str(info.registered_model_version)

    raise NotImplementedError("T4/T5")


def promote_if_good(version: str, recall: float, min_recall: float) -> bool:
    """recall 이 기준 이상이면 그 버전에 champion alias 를 붙이고 True. 아니면 아무것도 안 하고 False."""
    from mlflow import MlflowClient

    # TODO T6: 품질 게이트. 성능이 떨어진 모델이 자동으로 서빙되는 걸 막는다.
    #   - recall < min_recall 이면 이유를 print 하고 False (모델 버전은 등록돼 있지만 champion 은 예전 버전 그대로)
    #   - 아니면 MlflowClient().set_registered_model_alias(MODEL_NAME, CHAMPION_ALIAS, version) 하고 True
    #   - alias 는 한 버전에만 붙는다. 새 버전에 붙이면 예전 버전에서는 자동으로 떨어진다
    if recall < min_recall:
        print(f"recall {recall:.3f} < min_recall {min_recall:.3f}, champion 변경 없음")
        return False
    else:
        client = MlflowClient()
        client.set_registered_model_alias(MODEL_NAME, CHAMPION_ALIAS, version)
        print(f"recall {recall:.3f} >= min_recall {min_recall:.3f}, champion 을 v{version} 으로 변경")
        return True 
    raise NotImplementedError("T6")


def main() -> None:
    ap = argparse.ArgumentParser(description="IsolationForest 학습 + MLflow 기록/등록")
    ap.add_argument("--db", type=Path, default=DEFAULT_DB, help="학습 DB. 기본 ml/data/train_logs.db")
    ap.add_argument("--contamination", type=float, default=0.03, help="이상 비율 추정치. 합성 데이터 기본값과 맞춤")
    ap.add_argument("--n-estimators", type=int, default=200, help="트리 개수")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--test-ratio", type=float, default=0.3, help="뒤쪽 평가 구간 비율")
    ap.add_argument("--min-recall", type=float, default=0.8, help="champion 을 붙일 최소 test recall")
    args = ap.parse_args()

    f = load_features(args.db, with_labels=True)
    train, test = split_by_time(f, args.test_ratio)
    print(f"학습 {len(train):,}분 (이상 {int(train['is_anomaly'].sum())}) / 평가 {len(test):,}분 (이상 {int(test['is_anomaly'].sum())})")

    params = {"contamination": args.contamination, "n_estimators": args.n_estimators, "random_state": args.seed}
    # 라벨 없이 피처만으로 학습한다. 학습 구간에 섞인 이상 분도 그대로 들어간다 (contamination 이 그 비율을 알려 준다)
    model = IsolationForest(**params).fit(train[FEATURE_COLUMNS])

    # 평가 구간이 본 점수. train_ 쪽은 과적합/구간 차이 비교용
    metrics = {f"test_{k}": v for k, v in evaluate(model, test[FEATURE_COLUMNS], test["is_anomaly"], test["kind"]).items()}
    metrics |= {f"train_{k}": v for k, v in evaluate(model, train[FEATURE_COLUMNS], train["is_anomaly"], train["kind"]).items()}
    for k, v in metrics.items():
        print(f"  {k:28s} {v:.3f}")

    # 기준 분포는 "평소" 모습이어야 하니 학습 구간의 정상 분만 쓴다
    bins = make_reference_bins(train.loc[train["is_anomaly"] == 0, FEATURE_COLUMNS])

    tracking_uri = os.environ.get("MLFLOW_TRACKING_URI", DEFAULT_TRACKING_URI)
    run_params = params | {"test_ratio": args.test_ratio, "features": ",".join(FEATURE_COLUMNS)}
    version = log_to_mlflow(model, run_params, metrics, bins, train[FEATURE_COLUMNS].head(5), tracking_uri)
    promoted = promote_if_good(version, metrics["test_recall"], args.min_recall)
    print(f"{MODEL_NAME} v{version} 등록, champion={'이 버전' if promoted else '변경 없음'}")


if __name__ == "__main__":
    main()
