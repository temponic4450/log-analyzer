# 2026-12-05 14:25:13 +0900
# 10주차 2단계: 이상 탐지 학습용 합성 Apache Common Log 생성기
#
# etl/logs.db 는 100줄뿐이라 분 단위 피처를 만들 수 없다. 그래서
#   1) 평소 트래픽(낮엔 많고 밤엔 적음)을 분 단위로 만들고
#   2) 이상 구간(에러 폭주·404 스캔·트래픽 폭증)을 몇 분씩 끼워 넣고
#   3) Apache Common Log 텍스트(.log)로 쓴 뒤
#   4) 기존 ETL(LogParser → ETLModule)로 별도 학습 DB에 적재하고
#   5) 분마다 정답 라벨을 labels 테이블에 남긴다.
# 실제 ETL 경로를 그대로 거치므로 features.py 는 etl/logs.db 와 같은 logs 스키마만 알면 된다.
#
# 실행 (루트에서):
#   .venv/bin/python ml/synth_logs.py                 # 기본: 3일치, seed 42
#   .venv/bin/python ml/synth_logs.py --days 7 --seed 1
# 산출물 (git 에 넣지 않음, seed 로 언제든 다시 만든다):
#   ml/data/synth_access.log   원본 로그 텍스트
#   ml/data/train_logs.db      logs 테이블(etl/logs.db 와 같은 스키마) + labels 테이블

import argparse
import datetime as dt
import sqlite3
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
# etl.py 가 "from parser import ..." 를 쓰므로 etl/ 를 import 경로에 넣는다
sys.path.insert(0, str(ROOT / "etl"))
from etl import ETLModule  # noqa: E402

KST = dt.timezone(dt.timedelta(hours=9))
DEFAULT_OUT = ROOT / "ml" / "data"

# ── 평소 트래픽 설정 ─────────────────────────────────────
BASE_RATE = 30          # 분당 평균 요청 수 (하루 평균)
DAILY_AMPLITUDE = 0.6   # 낮/밤 차이. 0.6 이면 새벽 ~12, 오후 ~48
IP_POOL_SIZE = 300      # 평소 접속하는 클라이언트 IP 수

# (경로, 가중치, 평균 응답 크기 bytes, 메서드)
NORMAL_PATHS = [
    ("/index.html", 30, 2326, "GET"),
    ("/about.html", 8, 512, "GET"),
    ("/products", 20, 4096, "GET"),
    ("/products/detail", 15, 3072, "GET"),
    ("/static/app.js", 10, 15360, "GET"),
    ("/static/style.css", 8, 6144, "GET"),
    ("/login", 4, 1024, "POST"),
    ("/api/cart", 3, 256, "POST"),
    ("/search", 2, 2048, "GET"),
]
# 평소 상태코드 분포: 에러 약 1.5%
NORMAL_STATUS = [(200, 0.94), (304, 0.03), (404, 0.015), (500, 0.01), (503, 0.005)]

# 404 스캔 때 두드리는 경로 (취약점 스캐너 흉내)
SCAN_PATHS = ["/wp-admin", "/wp-login.php", "/.env", "/.git/config", "/phpmyadmin",
              "/admin", "/config.php", "/backup.zip", "/server-status", "/xmlrpc.php"]

# ── 이상 구간 종류 ───────────────────────────────────────
#   error_burst   : 요청 수는 평소인데 5xx 비율이 30~70% 로 치솟음 (DB 장애 같은 상황)
#   scan_404      : IP 1개가 분당 50~150번 없는 경로를 두드림 → 404 급증
#   traffic_spike : IP 3~5개가 평소의 4~8배 요청 (봇·크롤러 폭주). 상태코드는 정상
ANOMALY_KINDS = ["error_burst", "scan_404", "traffic_spike"]


def plan_anomalies(n_minutes: int, ratio: float, rng: np.random.Generator) -> list[tuple[int, int, str]]:
    """이상 구간 (시작 분, 길이, 종류) 목록. 전체 분의 약 ratio 만큼, 서로 겹치지 않게."""
    target = int(n_minutes * ratio)
    taken = np.zeros(n_minutes, dtype=bool)
    events: list[tuple[int, int, str]] = []
    covered = 0
    tries = 0
    while covered < target and tries < 10_000:
        tries += 1
        length = int(rng.integers(3, 16))  # 3~15분
        start = int(rng.integers(0, n_minutes - length))
        # 앞뒤 10분 여유를 두어 구간끼리 붙지 않게 한다
        lo, hi = max(0, start - 10), min(n_minutes, start + length + 10)
        if taken[lo:hi].any():
            continue
        taken[start:start + length] = True
        events.append((start, length, str(rng.choice(ANOMALY_KINDS))))
        covered += length
    return sorted(events)


def fmt_time(t: dt.datetime) -> str:
    """Apache 시간 형식: 16/Aug/2026:09:00:00 +0900"""
    return t.strftime("%d/%b/%Y:%H:%M:%S %z")


def make_line(ip: str, t: dt.datetime, method: str, path: str, status: int, size: int | None) -> str:
    size_str = "-" if size is None else str(size)
    return f'{ip} - - [{fmt_time(t)}] "{method} {path} HTTP/1.1" {status} {size_str}'


def generate(days: float, seed: int, anomaly_ratio: float, start: dt.datetime) -> tuple[list[str], pd.DataFrame]:
    """로그 줄 목록과 분 단위 라벨 DataFrame 을 만든다."""
    rng = np.random.default_rng(seed)
    n_minutes = int(days * 24 * 60)

    # 평소 IP: 일부 IP 가 더 자주 오도록 Zipf 비슷한 가중치
    ips = [f"10.{rng.integers(0, 256)}.{rng.integers(0, 256)}.{rng.integers(1, 255)}" for _ in range(IP_POOL_SIZE)]
    ip_w = 1.0 / np.arange(1, IP_POOL_SIZE + 1) ** 0.8
    ip_w /= ip_w.sum()

    path_w = np.array([p[1] for p in NORMAL_PATHS], dtype=float)
    path_w /= path_w.sum()
    status_codes = [s for s, _ in NORMAL_STATUS]
    status_w = np.array([w for _, w in NORMAL_STATUS])
    status_w /= status_w.sum()

    events = plan_anomalies(n_minutes, anomaly_ratio, rng)
    kind_of_minute: dict[int, str] = {}
    for s, length, kind in events:
        for m in range(s, s + length):
            kind_of_minute[m] = kind

    lines: list[str] = []
    labels: list[dict] = []

    def normal_requests(minute_start: dt.datetime, count: int, status_p: np.ndarray) -> list[tuple]:
        reqs = []
        secs = np.sort(rng.uniform(0, 60, count))
        for sec in secs:
            path, _, mean_size, method = NORMAL_PATHS[rng.choice(len(NORMAL_PATHS), p=path_w)]
            status = int(rng.choice(status_codes, p=status_p))
            if status == 304:
                size = None          # 304 는 본문이 없다 → "-"
            elif status >= 400:
                size = int(rng.integers(150, 400))  # 에러 페이지는 작다
            else:
                size = max(1, int(rng.lognormal(np.log(mean_size), 0.3)))
            reqs.append((sec, rng.choice(ips, p=ip_w), method, path, status, size))
        return reqs

    for m in range(n_minutes):
        minute_start = start + dt.timedelta(minutes=m)
        # 하루 주기: 오후 2시쯤 가장 많고 새벽 2시쯤 가장 적다
        hour = minute_start.hour + minute_start.minute / 60
        rate = BASE_RATE * (1 + DAILY_AMPLITUDE * np.sin(2 * np.pi * (hour - 8) / 24))
        count = int(rng.poisson(rate))
        kind = kind_of_minute.get(m)

        if kind == "error_burst":
            err = rng.uniform(0.3, 0.7)
            # 성공 쪽 비율을 줄이고 500/503 에 err 만큼 몰아준다
            p = np.array([0.94, 0.03, 0.015, 0.0, 0.0]) * (1 - err) / 0.985
            p[3], p[4] = err * 0.6, err * 0.4
            reqs = normal_requests(minute_start, count, p / p.sum())
        else:
            reqs = normal_requests(minute_start, count, status_w)

        if kind == "scan_404":
            scanner = f"203.0.113.{rng.integers(1, 255)}"  # 문서용 예약 대역 (실제 IP 아님)
            n = int(rng.integers(50, 151))
            for sec in rng.uniform(0, 60, n):
                reqs.append((sec, scanner, "GET", str(rng.choice(SCAN_PATHS)), 404, int(rng.integers(150, 300))))
        elif kind == "traffic_spike":
            bots = [f"198.51.100.{rng.integers(1, 255)}" for _ in range(int(rng.integers(3, 6)))]
            n = int(rate * rng.uniform(3, 7))  # 평소분 포함 총 4~8배
            for sec in rng.uniform(0, 60, n):
                path, _, mean_size, _ = NORMAL_PATHS[rng.choice(len(NORMAL_PATHS), p=path_w)]
                reqs.append((sec, str(rng.choice(bots)), "GET", path, 200,
                             max(1, int(rng.lognormal(np.log(mean_size), 0.3)))))

        reqs.sort(key=lambda r: r[0])
        for sec, ip, method, path, status, size in reqs:
            t = minute_start + dt.timedelta(seconds=float(sec))
            lines.append(make_line(str(ip), t.replace(microsecond=0), method, path, status, size))

        labels.append({
            "minute": minute_start.strftime("%Y-%m-%d %H:%M"),  # KST 기준 분
            "is_anomaly": int(kind is not None),
            "kind": kind or "normal",
        })

    return lines, pd.DataFrame(labels)


def main() -> None:
    ap = argparse.ArgumentParser(description="이상 탐지 학습용 합성 로그 생성")
    ap.add_argument("--days", type=float, default=3, help="생성할 기간(일). 기본 3")
    ap.add_argument("--seed", type=int, default=42, help="난수 seed. 같은 seed 면 같은 데이터")
    ap.add_argument("--anomaly-ratio", type=float, default=0.03, help="이상 분 비율. 기본 0.03 (3%%)")
    ap.add_argument("--start", default="2026-11-01T00:00", help="시작 시각 (KST), 기본 2026-11-01T00:00")
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT, help="출력 폴더. 기본 ml/data")
    args = ap.parse_args()

    start = dt.datetime.fromisoformat(args.start).replace(tzinfo=KST)
    args.out.mkdir(parents=True, exist_ok=True)
    log_path = args.out / "synth_access.log"
    db_path = args.out / "train_logs.db"

    lines, labels = generate(args.days, args.seed, args.anomaly_ratio, start)
    log_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    # 기존 ETL 그대로: 파싱 → DataFrame → logs 테이블(replace)
    etl = ETLModule(log_path, db_path)
    df = etl.transform(etl.extract())
    etl.load()

    with sqlite3.connect(db_path) as conn:
        labels.to_sql("labels", conn, if_exists="replace", index=False)

    print(f"로그 {len(lines):,}줄 → {log_path}")
    print(f"logs 테이블 {len(df):,}행, labels 테이블 {len(labels):,}분 → {db_path}")
    print("분 단위 라벨 분포:")
    print(labels["kind"].value_counts().to_string())


if __name__ == "__main__":
    main()
