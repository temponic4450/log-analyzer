#!/usr/bin/env python3
# 2026-10-03 17:26:39 +0900
# 2026-10-03 17:34:50 +0900
# Kafka 개념은 날짜 기록이 아니라 솔루션 가이드다. docs/kafka/ 에 둔다.

from pathlib import Path

from fpdf import FPDF
from PIL import Image

HERE = Path(__file__).resolve().parent
OUT = HERE / "kafka_concept_flow.pdf"
FLOW = HERE / "diagrams" / "kafka_access_flow.png"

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


class KafkaPDF(FPDF):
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
        self.cell(0, 7, "Kafka 개념과 9주 작업 흐름  ·  2026-10-03", align="R")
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

    def add_image_fit(self, path: Path, max_h: float = 115) -> None:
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
    pdf = KafkaPDF()
    pdf.add_page()

    pdf.h1("Kafka 개념과 9주 작업 흐름")
    pdf.body("2026-10-03  ·  프로젝트: log-analyzer  ·  다음 작업: 9주 초")
    pdf.muted(
        "7–8주(Ollama 요약, 에러 설명, JSON 폴백, Docker 연동, 최근 에러)는 닫혔다. "
        "이 문서는 그 다음에 붙일 Kafka의 개념과, 이 저장소에서 손댈 범위만 적는다."
    )

    pdf.h2("한 줄")
    pdf.body(
        "Kafka는 로그를 저장하는 새 데이터베이스가 아니다. "
        "etl/run.py 가 tests/fixtures/test_access.log 를 직접 읽던 자리 앞에, 줄을 잠깐 모아 두는 통을 하나 둔다. "
        "SQLite와 FastAPI는 그대로다."
    )

    pdf.h2("기본 개념")
    pdf.bullet("브로커: Kafka 프로세스. Compose에 1개. 메타데이터는 KRaft가 들고, ZooKeeper는 없다.")
    pdf.bullet("토픽: 브로커 안의 이름 붙은 통. 이 프로젝트는 access-logs 하나. 표가 아니라 뒤에 덧붙는 줄의 목록이다.")
    pdf.bullet("파티션: 토픽을 나누는 칸. 1개만 쓰면 넣은 순서와 꺼내는 순서를 한 줄로 따라간다.")
    pdf.bullet("프로듀서: 통에 넣는 프로그램. test_access.log 를 읽어 한 줄씩 access-logs 에 보낸다.")
    pdf.bullet("컨슈머: 통에서 꺼내는 프로그램. 꺼낸 줄을 LogParser로 파싱하고 ETL로 SQLite에 넣는다.")
    pdf.bullet("오프셋: 컨슈머가 그 파티션에서 어디까지 읽었는지 적는 번호.")

    pdf.h2("지금 코드에서 갈라지는 지점")
    pdf.code_block(
        "지금   test_access.log → ETLModule.extract() → transform → load → logs.db → FastAPI\n"
        "다음   test_access.log → producer → topic access-logs\n"
        "                         → consumer → LogParser + ETL → logs.db → FastAPI"
    )
    pdf.body(
        "바뀌는 것은 extract() 의 입력이다. 지금은 파일 경로이고, 다음에는 토픽에서 꺼낸 줄이다. "
        "파서, DataFrame, SQLite, /logs /stats /summary /errors 는 지금 코드를 재사용한다. "
        "FastAPI는 토픽을 읽지 않는다."
    )

    pdf.add_image_fit(FLOW, max_h=125)
    pdf.caption("그림 1. 9주 최소 구성. 브로커 1개, topic access-logs, partition 1개.")

    pdf.h2("이번에 만들 것")
    pdf.bullet("Compose에 Kafka 1개. KRaft. ZooKeeper 컨테이너는 두지 않는다.")
    pdf.bullet("topic 1개, partition 1개. 이름 access-logs.")
    # 2026-10-03 17:38:47 +0900
    # 파서와 ETL은 etl/, 샘플 로그는 tests/fixtures/ 로 옮겼다.
    pdf.bullet("producer 스크립트 1개. tests/fixtures/test_access.log 를 읽어 토픽에 넣는다.")
    pdf.bullet("consumer 스크립트 1개. 줄을 꺼내 etl/parser.py 의 LogParser 와 etl/etl.py 의 ETLModule 로 etl/logs.db 에 적재한다.")
    pdf.bullet("적재가 끝나면 기존 API로 /api/v1/logs/stats 가 같은 DB를 읽는지 확인한다.")

    pdf.h2("이번에 하지 않을 것")
    pdf.bullet("Schema Registry, Kafka Streams, Flink, ksqlDB")
    pdf.bullet("Kafka를 Kubernetes에 올리기(Strimzi). 11–12주의 kind 대상은 FastAPI다.")
    pdf.bullet("파티션을 여러 개 두거나, 컨슈머를 여럿 띄우는 일")
    pdf.bullet("Ollama 호출 경로를 토픽에 연결하는 일. 요약은 SQLite를 읽은 뒤에 한다.")

    pdf.ln(1)
    pdf.muted("그림 원본: docs/kafka/diagrams/kafka_access_flow.dot")
    pdf.muted("생성 스크립트: docs/kafka/generate_kafka_concept_pdf.py")

    pdf.output(str(OUT))
    print(f"Wrote {OUT} ({pdf.pages_count} pages)")


if __name__ == "__main__":
    build()
