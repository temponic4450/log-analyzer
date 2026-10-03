# LogParser 파이썬 구조 파악 가이드

대상 파일: `main/parser.py`  
목적: 코드를 **읽는 순서 → 실행 흐름 → 직접 실험**으로 습득하기

---

## 1. 추천 학습 순서 (위에서 아래로)

코드를 한 번에 다 읽지 말고, **의존 관계가 얕은 것부터** 본다.

| 단계 | 무엇을 볼까 | 왜 먼저? |
|------|-------------|----------|
| 1 | `import` / `from` | 이 파일이 쓰는 도구(정규식, 경로, 타입, 로깅)를 안다 |
| 2 | `DEFAULT_LOG_PATTERN` | 파서가 “무엇을 찾는지”의 규칙 |
| 3 | `LogEntry` | 파싱 **결과 형태**(출력 계약) |
| 4 | `__init__` | 객체가 만들어질 때 패턴을 컴파일 |
| 5 | `parse_line` | 핵심 로직: 한 줄 → 딕셔너리 |
| 6 | `parse_lines` | 여러 줄 루프 + 예외 스킵 |
| 7 | `parse_file` | 파일 I/O + `parse_lines` 위임 |

한 줄 요약:

> **상수(규칙) → 타입(결과) → 한 줄 파싱 → 여러 줄 → 파일**

---

## 2. 모듈 구조 (부품 관계)

```
imports
   ├─ DEFAULT_LOG_PATTERN  (규칙)
   ├─ LogEntry             (결과 타입)
   └─ LogParser
         ├─ __init__       → 패턴 컴파일
         ├─ parse_line     → 한 줄 처리
         ├─ parse_lines    → 줄 스트림 처리 (parse_line 호출)
         └─ parse_file     → 파일 열기 후 parse_lines 호출
```

호출 방향은 항상:

`parse_file` → `parse_lines` → `parse_line`

---

## 3. 실행 순서도

### 3-1. `parse_file`

1. `file_path`를 `Path`로 변환
2. 파일 열기 시도
   - 실패 → 로그 후 `FileNotFoundError` 재발생
   - 성공 → `parse_lines(f)` 호출 후 결과 반환

### 3-2. `parse_lines` / `parse_line`

1. 각 줄 순회 (`enumerate(..., 1)` → 줄 번호)
2. 빈 줄이면 `continue`
3. `parse_line` 시도
   - 정규식 매칭 실패 → `ValueError` → warning 후 스킵
   - 성공 → `groupdict()` → `status`를 `int` → `LogEntry` append
4. 리스트 반환

---

## 4. 핵심 파이썬 개념 체크리스트

이 파일에서 실제로 쓰이는 개념만 골라 익힌다.

1. **정규식 (`re.compile`, named group `(?P<name>...)`)**  
   - `search`로 매칭, `groupdict()`로 이름→값 딕셔너리
2. **TypedDict**  
   - 일반 dict처럼 쓰되, 키와 타입을 문서화/검사에 활용
3. **클래스 / 인스턴스 상태**  
   - `__init__`에서 `self._pattern`에 컴파일 결과를 보관
4. **예외 처리**  
   - `raise`로 실패를 알림  
   - `try/except`로 “한 줄 실패 = 전체 중단 아님”
5. **컨텍스트 매니저 (`with open`)**  
   - 파일 자동 close
6. **타입 힌트**  
   - `Optional[str]`, `Iterator[str]`, `List[LogEntry]`, `str | Path`
7. **logging**  
   - `print` 대신 레벨별 메시지 (`warning`, `error`)

---

## 5. 능동적 습득법 (읽는 것만으로 끝내지 않기)

### A. 추적 읽기 (Trace)

샘플 로그 한 줄을 손으로 따라가며 변수 값을 적어 본다.

```text
127.0.0.1 - - [11/Aug/2026:10:00:00 +0900] "GET /index.html HTTP/1.1" 200
```

- `ip` = ?
- `method` = ?
- `path` = ?
- `status` = ? (문자열? 정수?)

### B. 깨뜨리기 실험

1. 패턴에 안 맞는 줄 → warning 나오는지
2. 빈 줄 → 스킵되는지
3. 없는 파일 경로 → `FileNotFoundError`인지
4. `status`가 숫자가 아닌 경우(의도적으로 패턴을 바꿔 테스트)

### C. 미니 퀴즈

- 왜 `__init__`에서 `compile`을 하는가? (매 줄 컴파일 비용 절약)
- 왜 `parse_file`이 `parse_lines`를 부르는가? (I/O와 파싱 분리)
- `parse_line`은 실패 시 왜 예외를 던지는가? (호출자가 정책 결정: 스킵 vs 중단)

### D. 한 줄 설명 연습

각 함수를 **한 문장**으로 말해 보기.

- `__init__`: …
- `parse_line`: …
- `parse_lines`: …
- `parse_file`: …

---

## 6. 15분 학습 루틴 예시

| 시간 | 활동 |
|------|------|
| 0–3분 | import + 상수 + LogEntry만 읽기 |
| 3–8분 | `parse_line`만 따라가며 정규식 매칭 상상 |
| 8–12분 | `parse_lines` 루프/예외 흐름 따라가기 |
| 12–15분 | REPL에서 `LogParser().parse_line(...)` 한 번 실행 |

---

## 7. 다음에 확장할 때 볼 지점

구조를 이해했다면, 아래만 바꿔도 기능이 확장된다.

- 패턴만 바꾸면 → Apache 등 다른 로그 포맷
- `LogEntry` 필드 추가 → 새 named group + TypedDict 키
- `parse_lines`를 generator로 바꾸면 → 대용량 파일 메모리 절약

---

## 부록: 관련 파일

- 순서도 이미지: `docs/parser/assets/*.png`
- Graphviz 원본: `docs/parser/diagrams/*.dot`
- PDF 버전: `docs/parser/parser_structure_guide.pdf`
