#!/usr/bin/env python3
# 2026-10-03 17:19:11 +0900
# 2026-10-03 17:27:30 +0900
# 원본 경로를 docs/20260828/ 로 바꿨다.
# 2026-10-03 저녁 기준 로드맵 스냅샷.
# 원본 docs/20260828/ai_mlops_study_roadmap_12weeks.pdf (2026-08-28) 는 덮어쓰지 않는다.
# 같은 날 오전에 만든 progress_20261003.pdf 는 7–8주 중간 기록으로 남긴다.

from pathlib import Path

from fpdf import FPDF

OUT = Path(__file__).resolve().parent / "20261003_ai_mlops_study_roadmap_12weeks.pdf"

FONT_CANDIDATES = [
    Path("/Users/LeeChangHwan/Library/Fonts/NanumGothic.ttf"),
    Path("/Users/LeeChangHwan/Library/Fonts/NanumGothic.otf"),
    Path("/Library/Fonts/Arial Unicode.ttf"),
]
FONT_BOLD_CANDIDATES = [
    Path("/Users/LeeChangHwan/Library/Fonts/NanumGothicBold.ttf"),
    Path("/Users/LeeChangHwan/Library/Fonts/NanumGothicBold.otf"),
    Path("/Users/LeeChangHwan/Library/Fonts/NanumGothic.ttf"),
]


def pick_font(candidates: list[Path]) -> Path:
    for path in candidates:
        if path.exists():
            return path
    raise FileNotFoundError("No Korean-capable font found")


class RoadmapSnapshotPDF(FPDF):
    def __init__(self) -> None:
        super().__init__(format="A4")
        self.set_auto_page_break(auto=True, margin=16)
        self.set_margins(14, 14, 14)
        regular = pick_font(FONT_CANDIDATES)
        bold = pick_font(FONT_BOLD_CANDIDATES)
        self.add_font("KR", "", str(regular))
        self.add_font("KR", "B", str(bold))

    def _reset_x(self) -> None:
        self.set_x(self.l_margin)

    def header(self) -> None:
        if self.page_no() == 1:
            return
        self.set_font("KR", "", 9)
        self.set_text_color(100, 100, 100)
        self.cell(0, 7, "AI/MLOps 12주 로드맵  ·  20261003 스냅샷  ·  log-analyzer", align="R")
        self.ln(3)
        self.set_draw_color(200, 200, 200)
        self.line(self.l_margin, self.get_y(), self.w - self.r_margin, self.get_y())
        self.ln(5)
        self._reset_x()

    def footer(self) -> None:
        self.set_y(-14)
        self.set_font("KR", "", 9)
        self.set_text_color(120, 120, 120)
        self.cell(0, 8, f"{self.page_no()}", align="C")

    def h1(self, text: str) -> None:
        self._reset_x()
        self.set_font("KR", "B", 16)
        self.set_text_color(30, 60, 100)
        self.multi_cell(0, 9, text)
        self.ln(1)

    def h2(self, text: str) -> None:
        self.ln(2)
        self._reset_x()
        self.set_font("KR", "B", 12.5)
        self.set_text_color(40, 80, 120)
        self.multi_cell(0, 7, text)
        self.ln(0.5)

    def h3(self, text: str) -> None:
        self.ln(1.2)
        self._reset_x()
        self.set_font("KR", "B", 11)
        self.set_text_color(50, 50, 50)
        self.multi_cell(0, 6.2, text)
        self.ln(0.3)

    def body(self, text: str) -> None:
        self._reset_x()
        self.set_font("KR", "", 10.5)
        self.set_text_color(30, 30, 30)
        self.multi_cell(0, 6, text)
        self.ln(0.35)

    def muted(self, text: str) -> None:
        self._reset_x()
        self.set_font("KR", "", 10)
        self.set_text_color(80, 80, 80)
        self.multi_cell(0, 5.6, text)
        self.ln(0.3)

    def bullet(self, text: str) -> None:
        self._reset_x()
        self.set_font("KR", "", 10.5)
        self.set_text_color(30, 30, 30)
        self.multi_cell(0, 5.8, f"- {text}")

    def numbered(self, n: int, text: str) -> None:
        self._reset_x()
        self.set_font("KR", "", 10.5)
        self.set_text_color(30, 30, 30)
        self.multi_cell(0, 5.8, f"{n}. {text}")

    def code_block(self, text: str) -> None:
        self._reset_x()
        self.set_fill_color(245, 247, 250)
        self.set_font("KR", "", 8.8)
        self.set_text_color(40, 40, 40)
        self.multi_cell(0, 5, text, fill=True)
        self.ln(1.1)

    def status_row(self, week: str, status: str, note: str) -> None:
        self._reset_x()
        usable = self.epw
        w1, w2, w3 = usable * 0.18, usable * 0.18, usable * 0.64
        self.set_font("KR", "B", 9.5)
        self.set_fill_color(236, 242, 248)
        self.set_text_color(30, 60, 100)
        self.cell(w1, 7.2, week, border=0, fill=True)
        if status == "완료":
            self.set_text_color(30, 110, 60)
        elif status == "다음":
            self.set_text_color(160, 90, 20)
        else:
            self.set_text_color(70, 70, 70)
        self.cell(w2, 7.2, status, border=0, fill=True)
        self.set_font("KR", "", 9.5)
        self.set_text_color(40, 40, 40)
        self.cell(w3, 7.2, note, border=0, fill=True, new_x="LMARGIN", new_y="NEXT")
        self.ln(0.6)
        self._reset_x()

    def callout(self, title: str, text: str) -> None:
        self._reset_x()
        self.set_fill_color(248, 246, 236)
        self.set_font("KR", "B", 10)
        self.set_text_color(110, 80, 20)
        self.multi_cell(0, 6, title, fill=True)
        self._reset_x()
        self.set_font("KR", "", 10)
        self.set_text_color(50, 45, 30)
        self.multi_cell(0, 5.6, text, fill=True)
        self.ln(1.2)


def build() -> None:
    pdf = RoadmapSnapshotPDF()
    pdf.add_page()

    pdf.h1("AI/MLOps 전환 12주 로드맵")
    pdf.body("20261003 스냅샷  ·  프로젝트: log-analyzer")
    pdf.muted(
        "원본: docs/20260828/ai_mlops_study_roadmap_12weeks.pdf (개정 2026-08-28). 그 파일은 그대로 둔다. "
        "같은 날 오전 기록 docs/20261003/progress_20261003.pdf 는 7–8주 중간 상태다. "
        "이 문서는 7–8주를 닫은 뒤의 위치다."
    )

    pdf.h2("지금 위치")
    pdf.status_row("1–6주", "완료", "파서, ETL, SQLite, FastAPI, Docker, pytest")
    pdf.status_row("7–8주", "완료", "Ollama 요약, 에러 설명, JSON 폴백, Docker 연동, 최근 에러")
    pdf.status_row("9주 초", "다음", "Kafka 최소. topic 1개, producer/consumer 각 1개")
    pdf.status_row("9후–10주", "예정", "MLflow 실험 몇 건, GitHub Actions, 모니터링 개념")
    pdf.status_row("11–12주", "예정", "kind + YAML, Terraform, Helm 차트 1개, /metrics")

    pdf.h2("8월 28일 문서와의 차이")
    pdf.body(
        "2026-08-28 로드맵의 7–8주는 Ollama 설치와 gemma2:2b 실행, "
        "사용 계획(docs/ollama/ollama_setup_guide.md)까지였다. "
        "2026-10-03에 그 주의 여섯 항목을 코드와 실행으로 닫았다."
    )

    pdf.h2("7–8주에서 만든 것")
    pdf.bullet("ask_ollama: POST {OLLAMA_HOST}/api/chat, stream false. 기본 모델 gemma2:2b")
    pdf.bullet("GET /api/v1/logs/summary: 상태 코드 건수만 JSON 네 키로 요약")
    pdf.bullet("키가 빠지거나 값이 문자열이 아니면 200 + summary_raw. 500으로 끝내지 않음")
    pdf.bullet("GET /api/v1/logs/errors: status >= 400 을 시각 내림차순으로 10~20줄")
    pdf.bullet("프롬프트 필드는 method, path, status, ip. time 은 정렬에만 사용")
    pdf.bullet("docker-compose environment: OLLAMA_HOST=http://host.docker.internal:11434")
    pdf.body(
        "확인: 컨테이너 ai_log_analyzer_api 가 호스트 11434에 연결됐고, "
        "/summary 는 200이었다. /errors?limit=10 샘플은 DB에서 가장 최근 "
        "16/Aug/2026:13:45:05 +0900 부터 10줄과 일치했다."
    )
    pdf.body(
        "요약 문장과 JSON 키는 요청마다 다시 만든다. format json 은 문법만 맞추고, "
        "gemma2:2b 는 값을 배열로 넣는 일이 있어 그때는 summary_raw 로 떨어진다. "
        "로컬 uvicorn 의 기본 주소는 127.0.0.1:11434 이고, 컨테이너만 host.docker.internal 을 쓴다."
    )

    pdf.callout(
        "다음으로 할 일  ·  9주 초 (3~4일)",
        "배치 ETL과 SQLite, FastAPI는 유지한다. 로그 파일을 직접 읽던 자리 앞에 topic 하나만 둔다. "
        "Kafka를 Kubernetes에 올리지 않는다.",
    )

    pdf.add_page()
    pdf.h2("9주 초  ·  Kafka 최소")
    pdf.code_block(
        "test_access.log  →  producer  →  topic access-logs\n"
        "                              →  consumer  →  기존 LogParser + ETL  →  SQLite  →  FastAPI"
    )
    pdf.bullet("Compose에 Kafka 1개. KRaft. ZooKeeper 없음")
    pdf.bullet("topic 1개, partition 1개")
    pdf.bullet("producer / consumer 스크립트 각 1개")
    pdf.bullet("etl/parser.py 의 LogParser, etl/etl.py 의 ETLModule 재사용")
    pdf.bullet("SQLite 와 GET /api/v1/logs, /stats, /summary, /errors 는 그대로")
    pdf.body(
        "하지 말 것: Schema Registry, Kafka Streams, Flink, ksqlDB, "
        "Kafka를 Kubernetes에 올리기(Strimzi)."
    )

    pdf.h2("9주 후반 ~ 10주")
    pdf.bullet("MLflow: 요약 프롬프트와 모델 gemma2:2b 실험을 몇 건만 기록")
    pdf.bullet("GitHub Actions: pytest + Docker 이미지 빌드")
    pdf.bullet("모니터링 개념: API 헬스체크, 요청 수. Prometheus 연결은 11–12주")

    pdf.h2("11–12주  ·  아직 열지 않음")
    pdf.bullet("11주: kind 클러스터 1개, k8s YAML, FastAPI replicas 1. Ollama는 호스트에 둠")
    pdf.bullet("12주 초: 같은 리소스를 terraform/ 에 hashicorp/kubernetes provider 로 선언")
    pdf.bullet("12주 중: Helm으로 Prometheus 차트 1개 설치. FastAPI 차트는 작성하지 않음")
    pdf.bullet("12주 후반: /metrics, README, 아키텍처 한 장")
    pdf.body(
        "아키텍처 목표: 파일 → (Kafka on Compose) → SQLite → API(kind) → LLM(호스트). "
        "클라우드 클러스터와 Strimzi는 없다."
    )

    pdf.h2("이 날짜 폴더의 파일")
    pdf.bullet("progress_20261003.pdf: 오전. 7–8주 1–2번까지, 다음은 에러 설명")
    pdf.bullet("20261003_ai_mlops_study_roadmap_12weeks.pdf: 저녁. 7–8주 완료, 다음은 Kafka")
    pdf.muted("생성 스크립트: docs/20261003/generate_20261003_roadmap_pdf.py")

    pdf.output(str(OUT))
    print(f"Wrote {OUT} ({pdf.pages_count} pages)")


if __name__ == "__main__":
    build()
