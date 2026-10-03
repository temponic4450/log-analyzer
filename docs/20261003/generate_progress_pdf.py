#!/usr/bin/env python3
# 2026-10-03 16:39:19 +0900
# 2026-10-03 17:27:30 +0900
# 기준 문서 경로를 docs/20260828/ 로 바꿨다.
# 2026-10-03 기준 로드맵 진행 스냅샷 PDF.
# docs/20260828/ai_mlops_study_roadmap_12weeks.pdf 를 덮어쓰지 않고, 날짜 폴더에만 남긴다.

from pathlib import Path

from fpdf import FPDF

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent / "progress_20261003.pdf"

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


class ProgressPDF(FPDF):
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
        self.cell(0, 7, "log-analyzer 로드맵 스냅샷  ·  2026-10-03", align="R")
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
        elif status == "진행 중":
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
    pdf = ProgressPDF()
    pdf.add_page()

    pdf.h1("로드맵 진행 스냅샷")
    pdf.body("2026-10-03  ·  프로젝트: log-analyzer")
    pdf.muted(
        "기준 문서: docs/20260828/ai_mlops_study_roadmap_12weeks.md (개정 2026-08-28). "
        "그 PDF는 이 날짜 상태로 덮어쓰지 않는다. 이후 점검도 docs/YYYYMMDD/ 에 새로 남긴다."
    )

    pdf.h2("직전 기록과 오늘의 차이")
    pdf.body(
        "2026-08-28 로드맵의 지금 위치는 1–6주 완료, 7–8주는 Ollama를 설치하고 "
        "gemma2:2b를 실행한 뒤 사용 계획(docs/ollama/ollama_setup_guide.md)까지였다. "
        "오늘은 그 계획의 1번과 2번이 코드로 들어가 로컬 8000 포트에서 응답까지 확인된 상태다."
    )

    pdf.h2("지금 위치")
    pdf.status_row("1–6주", "완료", "파서, ETL, SQLite, FastAPI, Docker, pytest")
    pdf.status_row("7–8주", "진행 중", "요약 API까지. 에러 설명·JSON·Docker 연동은 남음")
    pdf.status_row("9–10주", "예정", "Kafka 최소 → MLflow/CI → 모니터링 개념")
    pdf.status_row("11–12주", "예정", "kind + YAML → Terraform → Helm 차트 1개 → 관측")

    pdf.h2("7–8주 체크리스트")
    pdf.muted("원본 순서 그대로. done 은 2026-10-03에 코드와 실행으로 확인한 항목이다.")
    pdf.bullet("done  FastAPI에서 Ollama POST /api/chat, stream: false. 함수 ask_ollama")
    pdf.bullet("done  /logs/stats 숫자만 넣어 3~5문장 요약. GET /api/v1/logs/summary")
    pdf.bullet("next  4xx/5xx 샘플 10~20줄만 넣어 원인 설명")
    pdf.bullet("todo  format: json. 파싱이 깨지면 원문을 폴백")
    pdf.bullet("todo  Docker의 API가 호스트 Ollama를 보게 하기. http://host.docker.internal:11434")
    pdf.bullet("todo  RAG는 벡터DB 없이, 최근 에러 로그 몇 줄을 프롬프트에 붙이는 수준")

    pdf.h2("오늘 확인한 동작")
    pdf.bullet("Ollama 프로세스가 127.0.0.1:11434 에서 수신 중")
    pdf.bullet("uvicorn api.log_db_to_api:app 이 127.0.0.1:8000 에서 수신 중")
    pdf.bullet("GET /api/v1/logs/stats 는 200. 상태 코드별 건수가 JSON으로 반환")
    pdf.bullet("GET /api/v1/logs/summary 는 200. 모델 gemma2:2b, 요약 문장 포함")
    pdf.body(
        "요약 문장은 서버에 저장되지 않는다. 새로고침마다 ask_ollama가 다시 호출되고, "
        "요청에 temperature나 seed가 없어서 같은 숫자로도 문장이 달라진다. "
        "docker-compose.yml 의 environment 는 아직 DB_PATH 만 있다. OLLAMA_HOST 는 없다."
    )

    pdf.callout(
        "다음에 할 일",
        "7–8주 3번. 4xx/5xx 로그만 10~20줄 골라 프롬프트에 넣고, 그 줄만 보고 원인을 설명하는 엔드포인트를 만든다. "
        "상태 코드 건수 요약(/summary)은 그대로 두고, 원문 로그를 넣는 경로는 새로 분리한다. "
        "표에 없는 경로나 원인을 추측하지 말라는 제약은 유지한다.",
    )

    pdf.h2("3번 다음에 이어서")
    pdf.numbered(4, "요약 또는 에러 설명을 format: json 으로 받고, JSON 파싱 실패 시 원문을 반환")
    pdf.numbered(5, "Compose environment 에 OLLAMA_HOST=http://host.docker.internal:11434 를 넣고 컨테이너에서 /summary 확인")
    pdf.numbered(6, "에러 설명에 쓰는 샘플을 최근 에러 몇 줄로 제한. 임베딩·벡터DB·LangChain 은 넣지 않음")
    pdf.body(
        "6번까지 끝나면 7–8주는 닫는다. 그 다음 주는 9주 초, Kafka 최소 구현이다. "
        "test_access.log 를 producer 로 topic access-logs 에 넣고, "
        "consumer 가 기존 LogParser 와 ETL 로 SQLite 에 적재한다. Compose, topic 1개, partition 1개."
    )

    pdf.h2("아직 열지 않는 것")
    pdf.bullet("9–10주: MLflow 실험 기록, GitHub Actions (pytest + 이미지 빌드)")
    pdf.bullet("11주: kind 클러스터, k8s YAML, FastAPI 1 replica")
    pdf.bullet("12주: Terraform, Helm 으로 Prometheus 차트 1개, /metrics, README")
    pdf.bullet("범위 밖: LangChain, 벡터DB, Strimzi, 클라우드 클러스터, Ingress, HPA")

    pdf.ln(2)
    pdf.muted(f"생성 스크립트: docs/20261003/generate_progress_pdf.py  ·  프로젝트 루트: {ROOT.name}")

    pdf.output(str(OUT))
    print(f"Wrote {OUT} ({pdf.pages_count} pages)")


if __name__ == "__main__":
    build()
