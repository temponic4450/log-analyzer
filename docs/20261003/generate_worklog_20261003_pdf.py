#!/usr/bin/env python3
# 2026-10-03 17:32:24 +0900
# 2026-10-03 작업 보고서 PDF. 출력은 이 날짜 폴더에만 둔다.

from pathlib import Path

from fpdf import FPDF
from PIL import Image

# 2026-10-03 17:34:50 +0900
# Kafka 흐름도는 솔루션 폴더 docs/kafka/diagrams/ 에 있다.
HERE = Path(__file__).resolve().parent
OUT = HERE / "worklog_20261003.pdf"
FLOW = HERE.parent / "kafka" / "diagrams" / "kafka_access_flow.png"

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


class WorklogPDF(FPDF):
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
        self.cell(0, 7, "작업 보고서  ·  2026-10-03  ·  Ollama 요약 / Docker 연동", align="R")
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

    def caption(self, text: str) -> None:
        self._reset_x()
        self.set_font("KR", "", 9)
        self.set_text_color(90, 90, 90)
        self.multi_cell(0, 5, text)
        self.ln(1)

    def add_image_fit(self, path: Path, max_h: float = 100) -> None:
        self._reset_x()
        if not path.exists():
            self.body(f"[이미지 없음: {path.name}]")
            return
        with Image.open(path) as image:
            width, height = image.size
        aspect = height / width
        draw_w = self.epw
        draw_h = draw_w * aspect
        if draw_h > max_h:
            draw_h = max_h
            draw_w = draw_h / aspect
        if self.get_y() + draw_h > self.h - self.b_margin - 10:
            self.add_page()
            self._reset_x()
        x = self.l_margin + (self.epw - draw_w) / 2
        self.image(str(path), x=x, w=draw_w, h=draw_h)
        self.ln(2)
        self._reset_x()


def build() -> None:
    pdf = WorklogPDF()
    pdf.add_page()

    pdf.h1("작업 보고서")
    pdf.body("일자: 2026-10-03  ·  프로젝트: log-analyzer  ·  범위: Ollama 요약 API, 에러 설명, Docker 연동")
    pdf.body(
        "이 문서는 오늘 7–8주에 붙인 Ollama 연동, 확인 중 본 응답, "
        "그리고 다음에 둘 Kafka 자리를 정리한 작업 보고서입니다."
    )

    pdf.h2("1. 작업 개요")
    pdf.body(
        "8/22에 SQLite API와 Docker까지 만들었다. "
        "8/28 로드맵의 7–8주는 Ollama 설치와 gemma2:2b 실행까지였다. "
        "오늘은 그 주의 나머지 항목을 코드와 실행으로 닫았다."
    )
    pdf.h3("1-1. 오늘 만든/고친 파일")
    pdf.bullet("api/log_db_to_api.py : Ollama 호출, 요약 JSON, 최근 에러 설명")
    pdf.bullet("docker/docker-compose.yml : OLLAMA_HOST=http://host.docker.internal:11434")
    pdf.bullet("docs/20261003/ : 진행 스냅샷, Kafka 개념, 이 보고서")
    pdf.bullet(".cursor/rules/docs-layout.mdc : 이후 문서는 날짜 폴더와 소프트웨어 폴더로 둔다")

    pdf.h3("1-2. 오늘 추가한 엔드포인트")
    pdf.bullet("GET /api/v1/logs/summary : 상태 코드 건수. 네 키가 문자열이면 그 키, 아니면 summary_raw")
    pdf.bullet("GET /api/v1/logs/errors?limit= : 4xx/5xx 최근 10~20줄. 기본 15. 원인 후보는 가설")
    pdf.body("기존 GET /api/v1/logs , /stats , /stats-ip 는 그대로다.")

    pdf.h2("2. 구현")
    pdf.numbered(1, "ask_ollama 는 POST {OLLAMA_HOST}/api/chat , stream false. response_format=json 이면 format 필드에 넣는다.")
    pdf.numbered(2, "요약 키는 severity, headline, error_rate_note, next_check. 빈 문자열이거나 배열이면 원문을 summary_raw 로 200.")
    pdf.numbered(3, "에러 줄의 time 은 16/Aug/2026:09:21:49 +0900 형식이다. 글자순 ORDER BY 는 월 이름 때문에 어긋날 수 있어 파이썬에서 시각 내림차순으로 정렬한다.")
    pdf.numbered(4, "프롬프트에는 method, path, status, ip 만 넣는다. time 은 최근 줄을 고를 때만 쓴다.")
    pdf.numbered(5, "DB_PATH, OLLAMA_HOST, OLLAMA_MODEL, SUMMARY_JSON_KEYS 는 import 바로 아래로 모았다.")
    pdf.numbered(6, "Compose environment 에 호스트 Ollama 주소를 넣었다. 코드 기본값 127.0.0.1 은 로컬 uvicorn용이다.")

    pdf.h2("3. 확인 중 본 동작")
    pdf.bullet("새로고침마다 요약 문장과 JSON 성공 여부가 바뀐다. 답을 저장하지 않는다.")
    pdf.bullet("gemma2:2b 가 네 키의 값을 배열로 주면 summary_raw 로 200이 된다. 500으로 끝내지 않는다.")
    pdf.bullet("컨테이너의 OLLAMA_HOST 는 http://host.docker.internal:11434 였고, 그 주소의 /api/tags 는 200이었다.")
    pdf.bullet("GET /errors?limit=10 샘플은 16/Aug/2026:13:45:05 +0900 부터의 최근 10줄과 일치했다.")
    pdf.body(
        "로컬 uvicorn과 컨테이너가 둘 다 8000을 쓴다. "
        "컨테이너를 띄운 뒤 로컬 프로세스는 멈춰 두었다. "
        "지금 http://127.0.0.1:8000 은 ai_log_analyzer_api 컨테이너다."
    )

    pdf.add_page()
    pdf.h2("4. 오늘 정리한 개념")
    pdf.bullet("Ollama /api/chat : stream false 이면 JSON 하나. 문장은 message.content. https://docs.ollama.com/api/chat")
    pdf.bullet("format json : 문법은 JSON으로 제한. 키 이름까지 강제하지는 않는다.")
    pdf.bullet("httpx.post : 연결 실패는 ConnectError(503), 시간 초과는 TimeoutException(504).")
    pdf.bullet("host.docker.internal : Mac Docker Desktop이 컨테이너에 넣어 주는 호스트 이름. 컨테이너의 127.0.0.1 은 그 컨테이너 자신이다.")

    pdf.h2("5. 문서 위치")
    pdf.bullet("기록: docs/20260822/ , docs/20260828/ , docs/20261003/")
    pdf.bullet("가이드: docs/fastapi/ , docs/ollama/ , docs/parser/ , docs/docker/")
    pdf.body("8/28 로드맵 원본은 덮어쓰지 않고 docs/20260828/ 로 옮겼다.")

    pdf.h2("6. 검증과 다음")
    pdf.bullet("/summary 200. 스키마가 깨진 응답은 summary_raw")
    pdf.bullet("/errors?limit=10 이 최근 10줄과 일치하고 설명 문장이 포함됨")
    pdf.bullet("컨테이너에서 호스트 Ollama 연결 확인")
    pdf.body(
        "다음은 9주 초 Kafka다. 배치 ETL과 SQLite, FastAPI는 유지하고 "
        "파일 읽기 앞에 topic access-logs 하나만 둔다. "
        "개념 노트는 docs/kafka/kafka_concept_flow.pdf ."
    )
    pdf.code_block(
        "test_access.log → producer → topic access-logs\n"
        "                            → consumer → LogParser + ETL → SQLite → FastAPI"
    )
    pdf.add_image_fit(FLOW, max_h=105)
    pdf.caption("그림 1. 다음에 붙일 Kafka 최소 흐름. 오늘은 구현하지 않았다.")

    pdf.ln(1)
    pdf.body("원본 메모: docs/20261003/worklog_20261003.md")

    pdf.output(str(OUT))
    print(f"Wrote {OUT} ({pdf.pages_count} pages)")


if __name__ == "__main__":
    build()
