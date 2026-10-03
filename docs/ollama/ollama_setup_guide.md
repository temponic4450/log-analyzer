# Ollama 환경 구성과 개념

일자: 2026-08-22  
장비: MacBook Pro 14 (M1 Pro, 16GB)  
방금 실행: `ollama run gemma2:2b`  
PDF: `docs/ollama/ollama_setup_guide.pdf`

## 현재 환경

- CLI: `/usr/local/bin/ollama` · 버전 **0.32.15**
- API: `http://127.0.0.1:11434`
- 모델 디렉터리: `~/.ollama/models`
- 로그: `~/.ollama/logs` ([macOS 문서](https://docs.ollama.com/macos))

| 모델 | 크기 | 비고 |
|------|------|------|
| `gemma2:2b` | 1.6GB, Q4_0, 2.6B | 방금 run, GPU 100% |
| `llama3:latest` | 4.7GB, 8B | 2년 전. 기본으로 쓰지 않음 |

## 이 프로젝트에서 쓸 것

1. **`POST /api/chat`**, `stream: false` — FastAPI가 한 번에 JSON 수신
2. **통계 요약** — `/logs/stats` 숫자만 넣고 3~5문장
3. **에러 설명** — 4xx/5xx 샘플 10~20줄만
4. **`format: json`** — 깨지면 원문 폴백
5. Docker API → 호스트 Ollama는 `http://host.docker.internal:11434`

## 공식 문서

- https://docs.ollama.com/quickstart
- https://docs.ollama.com/api/chat
- https://docs.ollama.com/api/generate
- https://ollama.com/library/gemma2:2b
