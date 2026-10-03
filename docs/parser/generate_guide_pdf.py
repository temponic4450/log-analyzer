#!/usr/bin/env python3
"""Generate docs/parser_structure_guide.pdf from learning content + flowcharts."""

from pathlib import Path
import sys

sys.path.insert(0, "/tmp/fpdf2_pkg")
from fpdf import FPDF

# 2026-10-03 17:27:30 +0900
# 가이드와 그림은 docs/parser/ 로 옮겼다.
HERE = Path(__file__).resolve().parent
ASSETS = HERE / "assets"
OUT = HERE / "parser_structure_guide.pdf"

# Prefer NanumGothic for Korean body text
FONT_CANDIDATES = [
    Path("/Users/LeeChangHwan/Library/Fonts/NanumGothic.ttf"),
    Path("/Users/LeeChangHwan/Library/Fonts/NanumGothic.otf"),
    Path("/Library/Fonts/Arial Unicode.ttf"),
    Path("/System/Library/Fonts/Supplemental/AppleGothic.ttf"),
]
FONT_BOLD_CANDIDATES = [
    Path("/Users/LeeChangHwan/Library/Fonts/NanumGothicBold.ttf"),
    Path("/Users/LeeChangHwan/Library/Fonts/NanumGothicBold.otf"),
    Path("/Users/LeeChangHwan/Library/Fonts/NanumGothic.ttf"),
    Path("/Library/Fonts/Arial Unicode.ttf"),
]


def pick_font(candidates: list[Path]) -> Path:
    for p in candidates:
        if p.exists():
            return p
    raise FileNotFoundError("No Korean-capable font found")


class GuidePDF(FPDF):
    def __init__(self) -> None:
        super().__init__(format="A4")
        self.set_auto_page_break(auto=True, margin=18)
        self.set_margins(14, 16, 14)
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
        self.cell(0, 8, "LogParser 파이썬 구조 파악 가이드", align="R")
        self.ln(4)
        self.set_draw_color(200, 200, 200)
        self.line(self.l_margin, self.get_y(), self.w - self.r_margin, self.get_y())
        self.ln(6)
        self._reset_x()

    def footer(self) -> None:
        self.set_y(-15)
        self.set_font("KR", "", 9)
        self.set_text_color(120, 120, 120)
        self.cell(0, 10, f"{self.page_no()}", align="C")

    def h1(self, text: str) -> None:
        self._reset_x()
        self.set_font("KR", "B", 18)
        self.set_text_color(30, 60, 100)
        self.multi_cell(0, 10, text)
        self.ln(2)

    def h2(self, text: str) -> None:
        self.ln(3)
        self._reset_x()
        self.set_font("KR", "B", 14)
        self.set_text_color(40, 80, 120)
        self.multi_cell(0, 8, text)
        self.ln(1)

    def h3(self, text: str) -> None:
        self.ln(2)
        self._reset_x()
        self.set_font("KR", "B", 12)
        self.set_text_color(50, 50, 50)
        self.multi_cell(0, 7, text)
        self.ln(1)

    def body(self, text: str) -> None:
        self._reset_x()
        self.set_font("KR", "", 11)
        self.set_text_color(30, 30, 30)
        self.multi_cell(0, 6.5, text)
        self.ln(1)

    def bullet(self, text: str) -> None:
        self._reset_x()
        self.set_font("KR", "", 11)
        self.set_text_color(30, 30, 30)
        self.multi_cell(0, 6.5, f"- {text}")

    def numbered(self, n: int, text: str) -> None:
        self._reset_x()
        self.set_font("KR", "", 11)
        self.set_text_color(30, 30, 30)
        self.multi_cell(0, 6.5, f"{n}. {text}")

    def code_block(self, text: str) -> None:
        self._reset_x()
        self.set_fill_color(245, 247, 250)
        self.set_font("KR", "", 9)
        self.set_text_color(40, 40, 40)
        self.multi_cell(0, 5, text, fill=True)
        self.ln(2)

    def add_image_fit(self, path: Path, max_h: float = 120) -> None:
        self._reset_x()
        if not path.exists():
            self.body(f"[이미지 없음: {path.name}]")
            return
        # Keep width within margins; page-break if image won't fit
        usable_h = self.h - self.get_y() - self.b_margin - 8
        if usable_h < 60:
            self.add_page()
            self._reset_x()
        self.image(str(path), w=self.epw)
        self.ln(4)
        self._reset_x()


def build() -> None:
    pdf = GuidePDF()
    pdf.add_page()

    pdf.h1("LogParser 파이썬 구조 파악 가이드")
    pdf.body("대상: main/parser.py")
    pdf.body(
        "이 문서는 코드를 유용하게 익히기 위한 읽기 순서, 실행 흐름(순서도), "
        "핵심 개념 체크리스트, 그리고 직접 실험하는 방법을 정리한 학습 노트입니다."
    )

    pdf.h2("1. 추천 학습 순서")
    pdf.body("의존 관계가 얕은 것부터 위에서 아래로 읽습니다.")
    steps = [
        "import / from — 이 파일이 쓰는 도구(정규식, Path, 타입, logging)",
        "DEFAULT_LOG_PATTERN — 파서가 무엇을 찾는지(규칙)",
        "LogEntry — 파싱 결과의 형태(출력 계약)",
        "__init__ — 객체가 만들어질 때 패턴 컴파일",
        "parse_line — 핵심: 한 줄 → LogEntry",
        "parse_lines — 여러 줄 루프 + 실패 줄 스킵",
        "parse_file — 파일 I/O 후 parse_lines에 위임",
    ]
    for i, s in enumerate(steps, 1):
        pdf.numbered(i, s)
    pdf.ln(1)
    pdf.body("한 줄 요약: 상수(규칙) → 타입(결과) → 한 줄 파싱 → 여러 줄 → 파일")

    pdf.h2("2. 모듈 구조 (부품 관계)")
    pdf.body(
        "호출 방향은 항상 parse_file → parse_lines → parse_line 입니다. "
        "아래 그림은 파일 안의 부품이 어떻게 연결되는지 보여줍니다."
    )
    pdf.add_image_fit(ASSETS / "module_structure.png", max_h=130)

    pdf.add_page()
    pdf.h2("3. 실행 순서도")
    pdf.h3("3-1. parse_file")
    pdf.bullet("file_path를 Path로 변환")
    pdf.bullet("파일 열기 시도 → 없으면 error 로그 후 FileNotFoundError 재발생")
    pdf.bullet("있으면 with로 열고 parse_lines(f) 결과를 반환")
    pdf.add_image_fit(ASSETS / "parse_file_flow.png", max_h=110)

    pdf.h3("3-2. parse_lines / parse_line")
    pdf.bullet("enumerate로 줄 번호와 함께 순회")
    pdf.bullet("빈 줄이면 continue")
    pdf.bullet("parse_line 시도 → 실패 시 warning 후 스킵, 성공 시 LogEntry append")
    pdf.add_image_fit(ASSETS / "parse_line_flow.png", max_h=140)

    pdf.add_page()
    pdf.h2("4. 핵심 파이썬 개념 체크리스트")
    concepts = [
        "정규식: re.compile, (?P<name>...), search, groupdict()",
        "TypedDict: dict처럼 쓰되 키/타입을 명시 (LogEntry)",
        "클래스 상태: __init__에서 self._pattern 보관",
        "예외: raise로 알림, try/except로 한 줄 실패를 전체 중단과 분리",
        "with open / Path.open: 파일 자동 close",
        "타입 힌트: Optional[str], Iterator[str], List[LogEntry], str | Path",
        "logging: print 대신 warning / error 레벨",
    ]
    for i, c in enumerate(concepts, 1):
        pdf.numbered(i, c)

    pdf.h2("5. 능동적 습득법")
    pdf.h3("A. 추적 읽기 (Trace)")
    pdf.body("아래 샘플 한 줄을 손으로 따라가며 변수 값을 적어 보세요.")
    pdf.code_block(
        '127.0.0.1 - - [11/Aug/2026:10:00:00 +0900] "GET /index.html HTTP/1.1" 200'
    )
    pdf.bullet("ip / method / path / status 각각 무엇이 되는가?")
    pdf.bullet("status는 처음엔 문자열인가, 마지막엔 정수인가?")

    pdf.h3("B. 깨뜨리기 실험")
    pdf.bullet("패턴에 안 맞는 줄 → warning이 나오는지")
    pdf.bullet("빈 줄 → 스킵되는지")
    pdf.bullet("없는 파일 경로 → FileNotFoundError인지")

    pdf.h3("C. 미니 퀴즈")
    pdf.bullet("왜 __init__에서 compile 하는가? → 매 줄 컴파일 비용 절약")
    pdf.bullet("왜 parse_file이 parse_lines를 부르는가? → I/O와 파싱 분리")
    pdf.bullet("왜 parse_line은 실패 시 예외를 던지는가? → 스킵/중단 정책을 호출자가 결정")

    pdf.h2("6. 15분 학습 루틴")
    pdf.bullet("0–3분: import + 상수 + LogEntry")
    pdf.bullet("3–8분: parse_line만 따라가며 정규식 매칭 상상")
    pdf.bullet("8–12분: parse_lines 루프/예외 흐름")
    pdf.bullet("12–15분: REPL에서 LogParser().parse_line(...) 실행")

    pdf.h2("7. 다음에 확장할 때")
    pdf.bullet("패턴만 바꾸면 → 다른 로그 포맷")
    pdf.bullet("LogEntry 필드 추가 → named group + TypedDict 키")
    pdf.bullet("parse_lines를 generator로 → 대용량 파일 메모리 절약")

    pdf.ln(4)
    pdf.body("관련 파일: docs/parser/parser_structure_guide.md, docs/parser/assets/*.png, docs/parser/diagrams/*.dot")

    pdf.output(str(OUT))
    print(f"Wrote {OUT}")


if __name__ == "__main__":
    build()
