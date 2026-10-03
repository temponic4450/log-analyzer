#!/usr/bin/env python3
"""Generate docs/worklog_20260822.pdf — today's work report + troubleshooting + docs notes."""

from pathlib import Path

from fpdf import FPDF
from PIL import Image

# 2026-10-03 17:27:30 +0900
# 작업 기록은 docs/20260822/ , Docker 그림은 docs/docker/assets/ 에 둔다.
HERE = Path(__file__).resolve().parent
ASSETS = HERE.parent / "docker" / "assets"
OUT = HERE / "worklog_20260822.pdf"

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
        self.cell(0, 7, "작업 보고서  ·  2026-08-22  ·  SQLite API / Docker pytest", align="R")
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
        self.ln(1.5)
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
        self.ln(0.4)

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
        self.set_font("KR", "", 8.5)
        self.set_text_color(40, 40, 40)
        self.multi_cell(0, 5, text, fill=True)
        self.ln(1.2)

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

    pdf.h1("작업 보고서")
    pdf.body("일자: 2026-08-22  ·  프로젝트: log-analyzer  ·  범위: SQLite 연동 FastAPI, Docker 배포, pytest")
    pdf.body(
        "이 문서는 오늘 수정·구현한 내용, Docker에서 pytest가 실패한 원인과 조치, "
        "그리고 사용한 모듈을 공식 문서 기준으로 정리한 학습 보고서입니다."
    )

    pdf.h2("1. 작업 개요")
    pdf.body(
        "8/20에는 dummy 리스트를 반환하는 api/main.py를 만들었다. "
        "오늘은 그 다음 단계로, ETL이 만든 src/logs.db를 FastAPI가 직접 읽도록 바꿨고, "
        "같은 API를 Docker로 띄운 뒤 컨테이너 안에서 pytest를 돌렸다."
    )
    pdf.h3("1-1. 오늘 만든/고친 파일")
    pdf.bullet("api/log_db_to_api.py : SQLite 조회·통계 API")
    pdf.bullet("api/test_api.py : TestClient 기반 5개 테스트")
    pdf.bullet("api/requirements.txt : fastapi, uvicorn, httpx, pytest")
    pdf.bullet("docker/Dockerfile : 이미지 빌드, ENV DB_PATH / PYTHONPATH")
    pdf.bullet("docker/docker-compose.yml : 포트, 환경변수, api·src 볼륨")

    pdf.h3("1-2. API 엔드포인트")
    pdf.bullet("GET /api/v1/logs?status_code=&limit=  → 로그 목록")
    pdf.bullet("GET /api/v1/logs/stats  → status별 건수")
    pdf.bullet("GET /api/v1/logs/stats-ip  → IP별 건수")

    pdf.h2("2. 코드 리뷰에서 먼저 잡은 문제")
    pdf.body("Docker 배포 전, 샘플 코드에서 아래를 고쳤다. 컨테이너 오류와는 별개이지만 그대로 두면 필터 API가 깨진다.")
    pdf.h3("2-1. SQL 문법 오류")
    pdf.code_block('SELECT * FROM logs WHERE STATUS = ? where LIMIT ?')
    pdf.body(
        "WHERE가 두 번 들어가 SQLite가 near \"where\": syntax error 를 낸다. "
        "올바른 형태는 WHERE status = ? LIMIT ? 이다. 바인딩은 (status_code, limit) 튜플로 그대로 둔다."
    )
    pdf.h3("2-2. 상대 경로 ../../src/logs.db")
    pdf.body(
        "상대 경로는 파일 위치가 아니라 프로세스의 cwd 기준이다. "
        "프로젝트 루트에서 uvicorn을 켜면 두 칸 위(/)로 올라가 DB를 못 찾는다. "
        "그래서 __file__로 프로젝트 루트를 잡고, Docker에서는 DB_PATH 환경변수로 덮어쓰게 했다."
    )
    pdf.h3("2-3. if status_code: 대신 is not None")
    pdf.body(
        "0은 falsy라서 Optional 쿼리의 의미(없음=None)와 어긋난다. "
        "HTTP 상태코드 0은  practically 쓰이지 않지만, 문서상 올바른 검사는 is not None 이다."
    )

    pdf.add_page()
    pdf.h2("3. 트러블슈팅 — Docker pytest")
    pdf.h3("3-1. 증상")
    pdf.body("컨테이너에서 pytest api/test_api.py 를 실행하면 5개 테스트가 모두 실패했다.")
    pdf.code_block(
        "sqlite3.OperationalError: unable to open database file\n"
        "api/log_db_to_api.py  get_db_connection() → sqlite3.connect(DB_PATH)"
    )
    pdf.body(
        "스택의 줄 번호가 호스트의 최신 파일과 달랐다. "
        "호스트는 connect가 19번째 줄인데, 컨테이너 트레이스는 11번째 줄이었다. "
        "이미지가 예전 api 코드를 실행하고 있다는 신호다."
    )

    pdf.h3("3-2. 원인")
    pdf.numbered(1, "이미지에 복사된 api/log_db_to_api.py가 예전 상대경로(../../src/logs.db)를 사용")
    pdf.numbered(2, "WORKDIR=/app 에서 ../../src 는 /src/logs.db 로 해석된다. /src 디렉터리 자체가 없음")
    pdf.numbered(
        3,
        "sqlite3.connect는 파일이 없어도 부모 폴더가 있으면 빈 DB를 만든다. "
        "부모 폴더가 없으면 unable to open database file 만 낸다.",
    )
    pdf.numbered(4, "compose는 ../src:/app/src 만 마운트해서, 호스트에서 고친 api 경로 로직이 컨테이너에 반영되지 않음")

    pdf.h3("3-3. 조치")
    pdf.bullet("Dockerfile: ENV DB_PATH=/app/src/logs.db , ENV PYTHONPATH=/app")
    pdf.bullet("compose: environment DB_PATH, volumes에 ../api:/app/api 추가")
    pdf.bullet("get_db_connection: 파일이 없으면 실제 경로를 보여 주는 FileNotFoundError")
    pdf.body("재빌드 후 컨테이너에서 테스트를 다시 돌렸다.")
    pdf.code_block(
        "cd docker\n"
        "docker compose build\n"
        "docker compose run --rm --no-deps web-api pytest api/test_api.py"
    )
    pdf.body("결과: 5 passed, 1 warning (Starlette TestClient / httpx deprecation). 기능 실패는 아님.")
    pdf.add_image_fit(ASSETS / "docker_db_path.png", max_h=100)
    pdf.caption("그림 1. Docker pytest 실패 원인과 조치 흐름")

    pdf.add_page()
    pdf.h2("4. 모듈·기능 개념 (공식 문서 기준)")

    pdf.h3("4-1. FastAPI Query")
    pdf.body(
        "문서: https://fastapi.tiangolo.com/tutorial/query-params/  "
        "경로에 들어가지 않은 함수 인자는 자동으로 쿼리 파라미터(?key=value)가 된다. "
        "URL의 값은 원래 문자열이지만, 타입 힌트가 int이면 FastAPI가 변환·검증한다. "
        "기본값이 있으면 생략 가능하고, 기본값을 None으로 두면 완전한 optional이다."
    )
    pdf.body(
        "추가 검증은 Query()로 한다. 문서: https://fastapi.tiangolo.com/tutorial/query-params-str-validations/  "
        "오늘 코드의 limit: int = Query(100, ge=1, le=1000) 는 "
        "기본 100, 최소 1, 최대 1000이다. 범위를 벗어나면 422를 준다."
    )
    pdf.code_block(
        "status_code: Optional[int] = Query(None, description=\"HTTP 상태 코드 필터\")\n"
        "limit: int = Query(100, ge=1, le=1000, description=\"조회할 최대 개수\")"
    )

    pdf.h3("4-2. typing.Optional")
    pdf.body(
        "문서: https://docs.python.org/3/library/typing.html#typing.Optional  "
        "Optional[int] 는 int | None 과 같다. FastAPI는 이 힌트로 "
        "쿼리가 없을 때 None, 있을 때 int 변환을 결정한다. "
        "값이 있는지 볼 때는 if status_code가 아니라 if status_code is not None 이 맞다."
    )

    pdf.h3("4-3. sqlite3 연결과 Row")
    pdf.body(
        "문서: https://docs.python.org/3/library/sqlite3.html  "
        "sqlite3.connect(path)는 파일 DB에 연결한다. "
        "execute()의 ? 는 플레이스홀더다. 값을 문자열로 이어 붙이지 않으므로 SQL 인젝션을 피한다."
    )
    pdf.body(
        "conn.row_factory = sqlite3.Row 를 설정하면 fetch 결과가 컬럼 이름으로 접근 가능한 Row가 된다. "
        "문서도 Row를 인덱스와 키 둘 다 지원하는 타입으로 설명한다. "
        "dict(row)로 바꾸면 FastAPI가 바로 JSON으로 직렬화한다."
    )

    pdf.h3("4-4. uvicorn / ASGI")
    pdf.body(
        "문서: https://www.uvicorn.org/  "
        "uvicorn은 ASGI 서버다. FastAPI 앱 객체를 직접 listen하지 않고, "
        "모듈:변수 형태로 넘긴다. CMD [\"uvicorn\", \"api.log_db_to_api:app\", ...] 에서 "
        "api.log_db_to_api는 모듈, app은 그 안의 FastAPI 인스턴스다. "
        "--host 0.0.0.0 은 컨테이너 밖에서 포트를 열기 위해 필요하다."
    )

    pdf.add_page()
    pdf.h3("4-5. pytest와 FastAPI TestClient")
    pdf.body(
        "pytest 문서: https://docs.pytest.org/en/stable/how-to/assert.html  "
        "test_로 시작하는 함수의 assert가 실패하면 그 테스트가 fail이다."
    )
    pdf.body(
        "FastAPI 테스트 문서: https://fastapi.tiangolo.com/tutorial/testing/  "
        "TestClient는 실제 소켓을 열지 않고 앱에 HTTP를 보낸다. "
        "httpx를 쓰므로 requirements.txt에 httpx가 있어야 한다. "
        "from log_db_to_api import app 후 client.get(\"/api/v1/logs\")로 상태코드와 JSON을 검증한다."
    )

    pdf.h3("4-6. Docker ENV, WORKDIR, COPY")
    pdf.body(
        "Dockerfile ENV 문서: https://docs.docker.com/reference/dockerfile/#env  "
        "ENV KEY=value 는 이미지와 그 위에서 뜨는 프로세스의 환경변수다. "
        "오늘 API는 os.environ.get(\"DB_PATH\", 기본경로)로 읽으므로, "
        "컨테이너에서는 /app/src/logs.db를 강제할 수 있다."
    )
    pdf.body(
        "WORKDIR /app 은 이후 RUN/CMD의 작업 디렉터리다. "
        "COPY api/ ./api 와 COPY src/ ./src 는 빌드 컨텍스트(프로젝트 루트)에서 이미지로 복사한다. "
        "한 번 복사된 api는 이미지를 다시 빌드하기 전까지 예전 코드로 남는다."
    )

    pdf.h3("4-7. Compose volume bind mount")
    pdf.body(
        "문서: https://docs.docker.com/compose/how-tos/volume-bind-mounts/  "
        "volumes: - ../api:/app/api 는 호스트 폴더를 컨테이너 경로에 그대로 붙인다. "
        "이미지 안의 복사본 대신 지금 편집 중인 코드를 실행하므로, "
        "경로 수정을 반영하려고 매번 빌드할 필요가 줄어든다. src도 같이 마운트해 logs.db를 공유한다."
    )

    pdf.h3("4-8. os.environ / pathlib")
    pdf.body(
        "os.environ 문서: https://docs.python.org/3/library/os.html#os.environ  "
        "get(\"DB_PATH\", default)는 환경변수가 있으면 그 값, 없으면 로컬 기본 경로다. "
        "로컬 기본값은 __file__의 부모(프로젝트 루트)/src/logs.db 이다."
    )

    pdf.h2("5. 검증")
    pdf.bullet("호스트 DB 스키마: logs 테이블, 컬럼 ip, ident, user, time, method, path, protocol, status, size / 100행")
    pdf.bullet("컨테이너 pytest: 5 passed (목록, limit, status 필터, stats, stats-ip)")
    pdf.bullet("남은 경고: Starlette TestClient가 httpx 대신 httpx2를 권고. 테스트 실패 아님")

    pdf.h2("6. 아직 안 한 것 / 다음에")
    pdf.bullet("HTTPException, List 는 import만 있고 미사용")
    pdf.bullet("연결 close를 try/finally 또는 with로 묶기")
    pdf.bullet("total을 LIMIT 결과가 아니라 COUNT(*) 전체 건수로 분리")
    pdf.bullet("에러 비율(4xx+5xx / 전체) 집계는 주석에만 있고 구현 전")

    pdf.h2("7. 참고 문서 목록")
    pdf.bullet("https://fastapi.tiangolo.com/tutorial/query-params/")
    pdf.bullet("https://fastapi.tiangolo.com/tutorial/query-params-str-validations/")
    pdf.bullet("https://fastapi.tiangolo.com/tutorial/testing/")
    pdf.bullet("https://docs.python.org/3/library/sqlite3.html")
    pdf.bullet("https://docs.python.org/3/library/typing.html#typing.Optional")
    pdf.bullet("https://www.uvicorn.org/")
    pdf.bullet("https://docs.pytest.org/en/stable/how-to/assert.html")
    pdf.bullet("https://docs.docker.com/reference/dockerfile/#env")
    pdf.bullet("https://docs.docker.com/compose/how-tos/volume-bind-mounts/")

    pdf.ln(2)
    pdf.body("원본 메모: docs/20260822/worklog_20260822.md  ·  흐름도: docs/docker/assets/docker_db_path.png")

    pdf.output(str(OUT))
    print(f"Wrote {OUT} ({pdf.pages_count} pages)")


if __name__ == "__main__":
    build()
