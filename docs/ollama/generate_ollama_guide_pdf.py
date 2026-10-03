#!/usr/bin/env python3
"""Generate docs/ollama_setup_guide.pdf from this machine's Ollama setup + toy-project usage."""

from pathlib import Path

from fpdf import FPDF
from PIL import Image

# 2026-10-03 17:27:30 +0900
# 가이드와 그림은 docs/ollama/ 로 옮겼다.
HERE = Path(__file__).resolve().parent
ASSETS = HERE / "assets"
OUT = HERE / "ollama_setup_guide.pdf"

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
        self.cell(0, 7, "Ollama 환경 구성  ·  gemma2:2b  ·  log-analyzer", align="R")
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

    pdf.h1("Ollama 환경 구성과 개념")
    pdf.body(
        "일자: 2026-08-22  ·  장비: MacBook Pro 14 (M1 Pro, 16GB)  ·  "
        "방금 실행: ollama run gemma2:2b"
    )
    pdf.body(
        "Ollama는 로컬에서 LLM을 돌리는 런타임이다. 모델 파일을 받아 두고, "
        "CLI로 대화하거나 HTTP API(기본 포트 11434)로 FastAPI 같은 앱이 호출한다. "
        "클라우드 키가 필요 없다. 공식 시작 문서: https://docs.ollama.com/quickstart"
    )

    pdf.h2("1. 이 맥에 지금 구성된 환경")
    pdf.body("아래는 이 머신에서 확인한 값이다. 문서 일반론이 아니라 현재 상태다.")
    pdf.bullet("CLI: /usr/local/bin/ollama  ·  버전 0.32.15")
    pdf.bullet("서버: http://127.0.0.1:11434  (GET /api/version → 0.32.15)")
    pdf.bullet("모델 저장: ~/.ollama/models   로그: ~/.ollama/logs   (macOS 문서)")
    pdf.bullet("앱 데이터: ~/Library/Application Support/Ollama")
    pdf.bullet("설치 조건: macOS Sonoma+ , Apple Silicon은 CPU+GPU. https://docs.ollama.com/macos")

    pdf.h3("설치된 모델")
    pdf.bullet("gemma2:2b  ·  1.6GB  ·  GGUF Q4_0  ·  파라미터 2.6B  ·  방금 pull/run")
    pdf.bullet("llama3:latest  ·  4.7GB  ·  Q4_0  ·  8B  ·  2년 전 설치 (이 토이 프로젝트 기본으로 쓰지 않음)")

    pdf.h3("방금 실행한 gemma2:2b")
    pdf.body(
        "ollama run gemma2:2b 는 (1) 없으면 모델을 받고 (2) 메모리에 올린 뒤 (3) 대화 프롬프트를 연다. "
        "확인 시점 ollama ps: 프로세서 100% GPU, 컨텍스트 4096, 점유 약 1.9GB. "
        "모델 카드의 context_length는 8192이지만, 런타임은 기본 더 작게 잡을 수 있다. "
        "채팅 종료는 /bye ."
    )
    pdf.code_block(
        "ollama list          # 받은 모델\n"
        "ollama ps            # 지금 메모리에 올라간 모델\n"
        "ollama run gemma2:2b # 대화\n"
        "ollama stop gemma2:2b"
    )

    pdf.h2("2. Ollama 개념")
    pdf.h3("2-1. 서버와 모델은 분리된다")
    pdf.body(
        "Ollama 앱(또는 ollama serve)이 HTTP 서버를 띄운다. "
        "모델은 그 위에 올라가는 가중치 파일이다. "
        "run은 서버가 이미 떠 있으면 모델만 로드한다. FastAPI는 서버만 보면 된다."
    )
    pdf.add_image_fit(ASSETS / "ollama_stack.png", max_h=88)
    pdf.caption("그림 1. CLI / FastAPI → Ollama 서버 → gemma2:2b → M1 GPU")

    pdf.h3("2-2. GGUF와 quantization")
    pdf.body(
        "받은 파일 포맷은 GGUF다. Q4_0은 가중치를 4비트 근처로 줄인 양자화다. "
        "원본 2.6B를 FP16으로 두면 수 GB가 되지만, Q4_0는 1.6GB로 16GB 맥에 맞춘다. "
        "품질은 풀프리시전보다 조금 떨어진다. 토이 프로젝트에는 충분한 타협이다."
    )

    pdf.h3("2-3. 이름 규칙 name:tag")
    pdf.body(
        "gemma2:2b 에서 gemma2는 모델 패밀리, 2b는 크기 태그다. "
        "같은 패밀리에 9b, 27b가 있다. 16GB에서 9b는 가능하지만 Docker+Cursor와 같이 쓰면 빡빡하고, "
        "27b는 이 장비에서 최소 구성이 아니다."
    )

    pdf.add_page()
    pdf.h2("3. 이 토이 프로젝트에서 쓸 기능 (자세히)")
    pdf.body(
        "지금 API는 SQLite에서 목록·통계만 준다. Ollama를 붙이면 "
        "숫자를 사람이 읽는 문장으로 바꾸는 층이 생긴다. "
        "작은 모델(2B)이므로 긴 추론보다 짧은 요약·분류·JSON에 쓰는 것이 맞다."
    )
    pdf.add_image_fit(ASSETS / "ollama_log_flow.png", max_h=92)
    pdf.caption("그림 2. FastAPI가 DB를 읽고 Ollama에 요약을 맡기는 흐름")

    pdf.h3("3-1. 쓸 HTTP API — /api/chat 을 기본으로")
    pdf.body(
        "공식 API: https://docs.ollama.com/api/chat  및  https://docs.ollama.com/api/generate  "
        "서버 base URL은 http://localhost:11434 ."
    )
    pdf.body(
        "/api/generate 는 prompt 한 덩어리. /api/chat 은 messages 배열 "
        "(role=system|user|assistant). 이 프로젝트는 역할(로그 분석가)을 고정하고 "
        "통계 JSON을 user에 넣을 것이므로 /api/chat 이 맞다. "
        "FastAPI는 한 번에 JSON을 받아야 하므로 stream은 false. "
        "기본값이 true면 NDJSON 조각이 와서 파싱이 귀찮다."
    )
    pdf.code_block(
        "curl http://127.0.0.1:11434/api/chat -d '{\n"
        "  \"model\": \"gemma2:2b\",\n"
        "  \"stream\": false,\n"
        "  \"messages\": [\n"
        "    {\"role\": \"system\", \"content\": \"너는 웹 로그 분석가다. 한국어로 짧게.\"},\n"
        "    {\"role\": \"user\", \"content\": \"status 분포: 200=80, 404=15, 500=5\"}\n"
        "  ]\n"
        "}'"
    )
    pdf.body(
        "응답의 본문은 message.content 다. 메타(eval_count, total_duration)는 "
        "토큰 수·지연 측정에 쓴다. 2B는 초 단위로 끝나는 편이 정상이다."
    )

    pdf.h3("3-2. 기능 A — 통계 요약 (가장 먼저 붙일 것)")
    pdf.body(
        "이미 있는 GET /api/v1/logs/stats 와 /stats-ip 결과를 프롬프트에 넣는다. "
        "모델에게 원본 로그 100줄을 다 주지 않는다. 2B 컨텍스트와 품질 모두 버티지 못한다. "
        "집계 숫자만 주고 “3~5문장, 한국어, 추측이면 추측이라고 써라”고 제한한다."
    )
    pdf.bullet("입력: {status_distribution: [...], ip_distribution 상위 5}")
    pdf.bullet("출력 예: 전체 요청의 80%가 200이다. 500은 5건으로 적지만 /api 경로를 확인하라.")
    pdf.bullet("엔드포인트 초안: POST 또는 GET /api/v1/logs/summary → {summary: str, model: gemma2:2b}")

    pdf.h3("3-3. 기능 B — 에러 로그 설명")
    pdf.body(
        "status >= 400 인 행만 LIMIT 10~20으로 가져온다. "
        "각 줄의 method, path, status, ip만 넣고 “가능한 원인 후보를 짧게” 묻는다. "
        "2B는 실제 루트코즈를 모른다. 문장은 가설이다. 응답에 “DB에 없는 사실은 만들지 마”를 넣는다."
    )

    pdf.add_page()
    pdf.h3("3-4. 기능 C — 구조화 출력 (FastAPI가 다시 JSON으로)")
    pdf.body(
        "공식 generate/chat 모두 format 필드를 지원한다. "
        "\"json\" 이거나 JSON Schema 객체를 넣을 수 있다. "
        "문서 예: format.type=object + properties. "
        "이 프로젝트에선 예를 들어 "
        "{severity, headline, error_rate_note, next_check} 스키마를 강제하면 "
        "프론트/테스트가 편하다."
    )
    pdf.code_block(
        "{\n"
        "  \"model\": \"gemma2:2b\",\n"
        "  \"stream\": false,\n"
        "  \"format\": \"json\",\n"
        "  \"messages\": [{\"role\": \"user\", \"content\": \"...통계... JSON만 답해\"}]\n"
        "}"
    )
    pdf.body(
        "주의: gemma2:2b는 스키마를 자주 어긴다. 파싱 실패 시 원문을 summary_raw에 넣고 200을 주는 "
        "폴백을 두는 것이 토이 프로젝트에 맞다. 품질이 필요하면 나중에 qwen2.5:1.5b/3b와 비교한다."
    )

    pdf.h3("3-5. FastAPI에서 호출할 때")
    pdf.bullet("의존성: httpx (이미 requirements.txt에 있음). timeout은 30~60초")
    pdf.bullet("환경변수: OLLAMA_HOST=http://127.0.0.1:11434 , OLLAMA_MODEL=gemma2:2b")
    pdf.bullet("Ollama가 꺼져 있으면 연결 오류 → HTTP 503 + “ollama serve / 앱 실행” 메시지")
    pdf.bullet("Docker 안의 FastAPI → 호스트 Ollama는 http://host.docker.internal:11434")
    pdf.body(
        "컨테이너에 모델을 넣지 않는 편이 낫다. 16GB에서 이미지+모델 중복 로드는 부담이다. "
        "Ollama는 호스트에서 켜 두고, API 컨테이너만 호출하게 한다."
    )

    pdf.h3("3-6. 옵션 — 16GB에서 중요한 것만")
    pdf.body("공식 ModelOptions: temperature, top_p, seed, num_ctx, num_predict, keep_alive 등.")
    pdf.bullet("stream=false : FastAPI 한 방 응답")
    pdf.bullet("temperature 0.2~0.4 : 요약·분류는 낮게. 창작이 아님")
    pdf.bullet("num_predict 128~256 : 장문 금지. 2B가 횡설수설하는 것을 막음")
    pdf.bullet("num_ctx 2048 또는 4096 : 지금 ps가 4096. 올리면 메모리 증가")
    pdf.bullet("keep_alive : 기본 수 분. 0이면 언로드. 16GB면 \"2m\"~\"5m\"이면 충분")
    pdf.bullet("seed : 테스트에서 출력을 고정하고 싶을 때")

    pdf.h2("4. 자주 쓰는 CLI")
    pdf.code_block(
        "ollama pull gemma2:2b     # 받기만\n"
        "ollama run gemma2:2b      # 받기 + 대화\n"
        "ollama list / ollama ps\n"
        "ollama show gemma2:2b     # 템플릿·파라미터\n"
        "ollama rm gemma2:2b       # 디스크에서 삭제"
    )
    pdf.body(
        "대화 중 /bye 로 종료. 모델은 keep_alive 동안 RAM/GPU에 남는다. "
        "ps에 보여도 서버가 살아 있는 것이고, list는 디스크에 있는 목록이다."
    )

    pdf.add_page()
    pdf.h2("5. 이 장비에서 기억할 제약")
    pdf.bullet("통합 메모리 16GB. Cursor + Docker + gemma2:2b(약 2GB)는 가능")
    pdf.bullet("llama3:8b(4.7GB)를 같이 올리지 말 것. 쓸 때만 run")
    pdf.bullet("한국어 품질은 qwen 쪽이 나은 경우가 많음. 지금은 이미 run한 gemma2:2b로 파이프만 검증")
    pdf.bullet("로그 원문 전체를 프롬프트에 넣지 말 것. 집계+샘플만")

    pdf.h2("6. 다음에 코드로 붙일 순서")
    pdf.numbered(1, "호스트에서 curl /api/chat stream=false 한 번 성공시키기")
    pdf.numbered(2, "api에 OLLAMA_HOST / OLLAMA_MODEL 읽고 httpx post 하는 작은 함수")
    pdf.numbered(3, "GET /api/v1/logs/summary : stats를 넣어 요약 문자열 반환")
    pdf.numbered(4, "format=json + 파싱 폴백")
    pdf.numbered(5, "테스트: Ollama 없으면 skip, 있으면 키만 검증")

    pdf.h2("7. 공식 문서")
    pdf.bullet("Quickstart: https://docs.ollama.com/quickstart")
    pdf.bullet("macOS: https://docs.ollama.com/macos")
    pdf.bullet("Chat API: https://docs.ollama.com/api/chat")
    pdf.bullet("Generate API: https://docs.ollama.com/api/generate")
    pdf.bullet("모델 카드 gemma2:2b: https://ollama.com/library/gemma2:2b")

    pdf.ln(2)
    pdf.body("관련: docs/ollama/ollama_setup_guide.md , docs/ollama/assets/ollama_stack.png , docs/ollama/assets/ollama_log_flow.png")

    pdf.output(str(OUT))
    print(f"Wrote {OUT} ({pdf.pages_count} pages)")


if __name__ == "__main__":
    build()
