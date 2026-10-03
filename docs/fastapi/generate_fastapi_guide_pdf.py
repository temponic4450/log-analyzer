#!/usr/bin/env python3
"""Generate docs/fastapi_guide.pdf (A4, 5 pages max) from today's FastAPI notes."""

from pathlib import Path

from fpdf import FPDF
from PIL import Image

# 2026-10-03 17:27:30 +0900
# 가이드와 그림은 docs/fastapi/ 로 옮겼다.
HERE = Path(__file__).resolve().parent
ASSETS = HERE / "assets"
OUT = HERE / "fastapi_guide.pdf"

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
    for p in candidates:
        if p.exists():
            return p
    raise FileNotFoundError("No Korean-capable font found")


class GuidePDF(FPDF):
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
        self.cell(0, 7, "FastAPI 개념과 요청 흐름  ·  api/main.py", align="R")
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
        self.ln(0.5)

    def bullet(self, text: str) -> None:
        self._reset_x()
        self.set_font("KR", "", 10.5)
        self.set_text_color(30, 30, 30)
        self.multi_cell(0, 6, f"- {text}")

    def numbered(self, n: int, text: str) -> None:
        self._reset_x()
        self.set_font("KR", "", 10.5)
        self.set_text_color(30, 30, 30)
        self.multi_cell(0, 6, f"{n}. {text}")

    def code_block(self, text: str) -> None:
        self._reset_x()
        self.set_fill_color(245, 247, 250)
        self.set_font("KR", "", 9)
        self.set_text_color(40, 40, 40)
        self.multi_cell(0, 5, text, fill=True)
        self.ln(1.5)

    def caption(self, text: str) -> None:
        self._reset_x()
        self.set_font("KR", "", 9)
        self.set_text_color(90, 90, 90)
        self.multi_cell(0, 5, text)
        self.ln(1)

    def add_image_fit(self, path: Path, max_h: float = 95) -> None:
        self._reset_x()
        if not path.exists():
            self.body(f"[이미지 없음: {path.name}]")
            return
        with Image.open(path) as im:
            iw, ih = im.size
        aspect = ih / iw
        w = self.epw
        h = w * aspect
        if h > max_h:
            h = max_h
            w = h / aspect
        if self.get_y() + h > self.h - self.b_margin - 10:
            self.add_page()
            self._reset_x()
        x = self.l_margin + (self.epw - w) / 2
        self.image(str(path), x=x, w=w, h=h)
        self.ln(3)
        self._reset_x()


def build() -> None:
    pdf = GuidePDF()
    pdf.add_page()

    pdf.h1("FastAPI 개념과 요청 흐름")
    pdf.body("대상: api/main.py  ·  오늘 작성한 GET / 와 GET /logs 를 기준으로 정리한 학습 노트입니다.")

    pdf.h2("1. FastAPI가 하는 일")
    pdf.body(
        "FastAPI는 Python으로 HTTP API를 만드는 프레임워크입니다. "
        "함수에 @app.get(\"/경로\")를 붙이면 그 URL이 함수와 연결되고, "
        "반환한 dict는 자동으로 JSON이 됩니다."
    )
    pdf.body("오늘 코드의 부품은 아래와 같습니다.")
    pdf.bullet("app = FastAPI(...) : 애플리케이션. 라우트를 여기에 등록")
    pdf.bullet("@app.get(\"/\") : GET /  →  read_root")
    pdf.bullet("@app.get(\"/logs\") : GET /logs  →  get_logs")
    pdf.bullet("status_code: Optional[int] = None : 쿼리 ?status_code=  (없어도 됨)")
    pdf.bullet("fake_logs : 아직 DB 없이 쓰는 더미 데이터")

    pdf.body("서버 실행 (프로젝트 루트):")
    pdf.code_block("uvicorn api.main:app --reload")
    pdf.bullet("api.main = api/main.py 모듈,  app = 그 파일의 app 변수")
    pdf.bullet("--reload = 코드를 저장하면 서버가 자동 재시작")
    pdf.bullet("문서 UI: http://127.0.0.1:8000/docs  (Swagger에서 직접 요청 가능)")

    pdf.h2("2. 요청이 지나가는 층")
    pdf.body(
        "브라우저는 FastAPI를 직접 실행하지 않습니다. "
        "uvicorn이 ASGI 서버로서 HTTP를 받고, FastAPI가 경로·타입·함수를 담당합니다."
    )
    pdf.add_image_fit(ASSETS / "fastapi_stack.png", max_h=118)
    pdf.caption("그림 1. 클라이언트 → uvicorn → FastAPI → 핸들러 → JSON")

    pdf.add_page()
    pdf.h2("3. GET /logs 실행 흐름")
    pdf.body("오늘 핵심은 쿼리 파라미터입니다. 경로(/logs)는 같고, ? 뒤의 status_code만 달라집니다.")
    pdf.numbered(1, "GET /logs  또는  GET /logs?status_code=200")
    pdf.numbered(2, "FastAPI가 status_code를 Optional[int]로 맞춤")
    pdf.numbered(3, "값이 있으면 fake_logs에서 status가 같은 것만 필터")
    pdf.numbered(4, "{\"total\": n, \"logs\": [...]} JSON 반환")
    pdf.add_image_fit(ASSETS / "logs_query_flow.png", max_h=125)
    pdf.caption("그림 2. GET /logs 에서 쿼리 유무에 따라 갈라지는 흐름")

    pdf.h2("4. typing.Optional — 쿼리가 선택인 이유")
    pdf.body(
        "Optional[int] 는 “int 이거나 None” 입니다. Union[int, None] 과 같고, "
        "Python 3.10+ 에서는 int | None 으로도 씁니다."
    )
    pdf.code_block("def get_logs(status_code: Optional[int] = None):")
    pdf.bullet("타입 힌트 Optional[int] : FastAPI가 쿼리 문자열을 int로 변환·검증")
    pdf.bullet("= None : 쿼리를 안 붙여도 됨 (필수 파라미터가 아님)")
    pdf.bullet("쿼리 없음 → status_code is None → if status_code 는 거짓 → 전체 반환")
    pdf.bullet("?status_code=200 → 정수 200 → 필터 후 반환")
    pdf.bullet("?status_code=abc → int 변환 실패 → 422 Unprocessable Entity")

    pdf.add_page()
    pdf.h2("5. 핵심 용어")
    pdf.bullet("엔드포인트 : URL + HTTP 메서드 조합. 예) GET /logs")
    pdf.bullet("쿼리 파라미터 : 경로가 아니라 ?key=value. 예) ?status_code=200")
    pdf.bullet("타입 힌트 : 사람이 읽는 주석이 아니라, FastAPI가 변환·검증에 사용")
    pdf.bullet("ASGI : 비동기 Python 웹 서버 규격. uvicorn이 이를 구현")
    pdf.bullet("Pydantic BaseModel : JSON body 스키마. 오늘은 import만 해 두고 아직 미사용")

    pdf.h2("6. 직접 확인해 볼 것")
    pdf.bullet("GET /  →  {\"message\": \"hello, world!\"}")
    pdf.bullet("GET /logs  →  total 3")
    pdf.bullet("GET /logs?status_code=200  →  status 200만")
    pdf.bullet("GET /logs?status_code=500  →  status 500만")
    pdf.bullet("/docs 에서 같은 요청을 버튼으로 보내 보기")

    pdf.h2("7. 다음에 이어서")
    pdf.bullet("Path parameter : /logs/{id} 처럼 경로에 값을 넣기")
    pdf.bullet("POST + BaseModel : JSON body를 받아 로그를 추가")
    pdf.bullet("etl/ 파서를 API에 연결 : 파일 업로드 → 파싱 결과 JSON")

    pdf.ln(3)
    pdf.body("관련 파일: docs/fastapi/fastapi_guide.md, docs/fastapi/assets/fastapi_stack.png, docs/fastapi/assets/logs_query_flow.png")

    pdf.output(str(OUT))
    pages = pdf.pages_count
    print(f"Wrote {OUT} ({pages} pages)")
    if pages > 5:
        raise SystemExit(f"PDF is {pages} pages; keep it to 5 or fewer")


if __name__ == "__main__":
    build()
