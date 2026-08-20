# FastAPI 개념과 요청 흐름

대상: `api/main.py` (오늘 작성분)  
목적: FastAPI가 요청을 받아 JSON을 돌려주기까지의 흐름을 한눈에 보기

---

## 1. FastAPI가 하는 일

FastAPI는 **Python으로 HTTP API를 만드는 프레임워크**다.
함수에 `@app.get("/경로")`만 붙이면, URL이 그 함수와 연결된다.
반환 dict는 자동으로 JSON이 된다.

오늘 코드의 부품:

| 부품 | 역할 |
|------|------|
| `app = FastAPI(...)` | 애플리케이션. 라우트를 여기에 등록 |
| `@app.get("/")` | GET `/` → `read_root` |
| `@app.get("/logs")` | GET `/logs` → `get_logs` |
| `status_code: Optional[int] = None` | 쿼리 `?status_code=` (없어도 됨) |
| `fake_logs` | 아직 DB 없이 쓰는 더미 데이터 |

실행: 프로젝트 루트에서 `uvicorn api.main:app --reload`

- `api.main` = `api/main.py` 모듈
- `app` = 그 파일의 `app` 변수
- `--reload` = 저장하면 서버 재시작

문서 UI: http://127.0.0.1:8000/docs

---

## 2. 요청이 지나가는 층

클라이언트 → uvicorn(ASGI 서버) → FastAPI → 경로 매칭 → 타입 변환 → 핸들러 → JSON

uvicorn은 서버이고, FastAPI는 그 위에서 경로와 타입을 담당한다.

---

## 3. GET /logs 흐름

1. `GET /logs` 또는 `GET /logs?status_code=200`
2. FastAPI가 `status_code`를 `Optional[int]`로 맞춤
   - 쿼리 없음 → `None`
   - `?status_code=200` → 정수 `200`
   - `?status_code=abc` → 검증 실패 (422)
3. `if status_code:` 가 참이면 해당 status만 필터
4. `{"total": ..., "logs": ...}` JSON 반환

`Optional[int]` = `int | None`. `= None` 이므로 쿼리는 선택이다.

---

## 4. 핵심 용어

- **엔드포인트**: URL + HTTP 메서드 조합 (`GET /logs`)
- **쿼리 파라미터**: `?key=value` (경로가 아님)
- **타입 힌트**: FastAPI가 변환·검증에 사용
- **ASGI**: 비동기 Python 웹 서버 규격. uvicorn이 구현

---

## 5. 다음에 볼 것

- Path parameter: `/logs/{id}`
- POST + `BaseModel` (이미 import만 해 둠)
- 파서(`src/`)를 API에 연결
