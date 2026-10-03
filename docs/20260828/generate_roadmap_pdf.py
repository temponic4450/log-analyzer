#!/usr/bin/env python3
"""Generate docs/ai_mlops_study_roadmap_12weeks.pdf — revised 12-week roadmap."""

from pathlib import Path

from fpdf import FPDF

# 2026-10-03 17:27:30 +0900
# 2026-08-28 개정본은 docs/20260828/ 에 둔다. 이후 스냅샷은 docs/YYYYMMDD/ 에 새로 만든다.
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = HERE / "ai_mlops_study_roadmap_12weeks.pdf"
PARENT_COPY = ROOT.parent / "AI_MLOps_Study_Roadmap_12weeks.pdf"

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


class RoadmapPDF(FPDF):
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
        self.cell(0, 7, "AI/MLOps 전환 12주 로드맵  ·  개정  ·  log-analyzer", align="R")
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

    def code_block(self, text: str) -> None:
        self._reset_x()
        self.set_fill_color(245, 247, 250)
        self.set_font("KR", "", 8.8)
        self.set_text_color(40, 40, 40)
        self.multi_cell(0, 5, text, fill=True)
        self.ln(1.1)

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
    pdf = RoadmapPDF()
    pdf.add_page()

    pdf.h1("AI/MLOps 전환 12주 로드맵")
    pdf.body("개정판  ·  2026-08-28  ·  프로젝트: log-analyzer")
    pdf.body(
        "목표: 인프라/ETL 경험을 기반으로 AI Platform Engineer 또는 MLOps Engineer로 전환. "
        "원본 12주 골격은 그대로 두고, 지금까지 만든 코드를 기준으로 주차를 상세화했다. "
        "Kafka는 9주 초 3~4일(Compose). IaC·쿠버네티스는 11–12주에 개념+최소 구현만."
    )
    pdf.body(
        "최종 포트폴리오: AI Log Analyzer → FastAPI → Docker → Kafka(수집, Compose) → "
        "Ollama → MLflow/CI → Kubernetes(kind) → Terraform(IaC) → Helm(차트 1개) → Monitoring"
    )

    pdf.h2("0. 지금 위치")
    pdf.status_row("1–6주", "완료", "파서, ETL, SQLite, FastAPI, Docker, pytest")
    pdf.status_row("7–8주", "진행 중", "Ollama 환경 구성까지. Kafka는 이 주에 넣지 않음")
    pdf.status_row("9–10주", "예정", "Kafka 최소 → MLflow/CI → 모니터링 개념")
    pdf.status_row("11–12주", "예정", "kind + YAML → Terraform → Helm 차트 1개 → 관측")

    pdf.h2("원본 대비 바뀐 점")
    pdf.bullet("주 수, 목표, FastAPI / Docker / Ollama / MLflow / kind 순서는 유지")
    pdf.bullet("각 주를 log-analyzer 실제 파일과 산출물로 구체화")
    pdf.bullet("Kafka는 9주 초에만: topic 1개, producer/consumer 각 1개. Compose에만 둔다")
    pdf.bullet("11–12주: kind에 FastAPI YAML → 같은 리소스를 Terraform으로 한 번 더")
    pdf.bullet("Helm은 Prometheus 차트 설치만. 차트 작성·Strimzi·helm_release는 제외")

    pdf.h2("1–2주  ·  Python / Git 기초  ·  완료")
    pdf.muted("원본: Python 기초, Git, uv, 가상환경, 함수/클래스, 예외처리, 파일입출력. Cursor 리뷰·리팩터링.")
    pdf.body("이 프로젝트에서 익힌 것:")
    pdf.bullet("src/parser.py — 클래스, TypedDict, 정규식, logging")
    pdf.bullet("호출 흐름: parse_file → parse_lines → parse_line")
    pdf.bullet("한 줄 실패는 ValueError, 파일 없음은 FileNotFoundError")
    pdf.bullet("학습 노트: docs/parser/parser_structure_guide.md")

    pdf.h2("3–4주  ·  프로젝트 v1: 파서 + ETL  ·  완료")
    pdf.muted("원본: Apache/Nginx 로그 파서. Pandas ETL, SQLite 저장, GitHub 관리.")
    pdf.body("이 프로젝트에서 만든 것:")
    pdf.bullet("Apache Common Log 파서 (src/parser.py)")
    pdf.bullet("ETLModule (src/etl.py, src/run.py): Extract → Transform(DataFrame) → Load")
    pdf.bullet("샘플 src/test_access.log → src/logs.db (테이블 logs)")
    pdf.bullet("컬럼: ip, ident, user, time, method, path, protocol, status, size")
    pdf.body("이번 범위에서 안 해도 되는 것: Nginx 전용 파서, 대용량 generator 파서.")

    pdf.add_page()
    pdf.h2("5–6주  ·  FastAPI + Docker + pytest  ·  완료")
    pdf.muted("원본: FastAPI REST API, Docker/Compose, pytest.")
    pdf.body("이 프로젝트에서 만든 것:")
    pdf.bullet("dummy API(api/main.py) → SQLite API(api/log_db_to_api.py)")
    pdf.bullet("GET /api/v1/logs , /logs/stats , /logs/stats-ip")
    pdf.bullet("Dockerfile + docker-compose.yml, ENV DB_PATH, api/·src/ 볼륨")
    pdf.bullet("api/test_api.py 5개 테스트, 컨테이너에서 통과")
    pdf.bullet("학습 기록: docs/fastapi/fastapi_guide.md, docs/20260822/worklog_20260822.md")
    pdf.body(
        "필수는 아닌 남은 정리: DB 연결을 with로 묶기, total을 COUNT(*) 전체 건수로 분리. "
        "다음 주 진행을 막지 않는다."
    )

    pdf.h2("7–8주  ·  Ollama + 로그 요약 / RAG  ·  진행 중")
    pdf.muted("원본: Ollama + 소형 LLM(Qwen/Gemma). 로그 원인 요약, 간단한 RAG.")
    pdf.body("이미 한 것: Ollama 0.32.15, gemma2:2b 실행, docs/ollama/ollama_setup_guide.md.")
    pdf.body("이번 2주에 할 것. Kafka는 넣지 않는다.")
    pdf.numbered(1, "FastAPI에서 Ollama POST /api/chat 호출 (stream: false)")
    pdf.numbered(2, "/logs/stats 숫자만 넣어 3~5문장 요약 엔드포인트")
    pdf.numbered(3, "4xx/5xx 샘플 10~20줄로 원인 설명")
    pdf.numbered(4, "format: json 실패 시 원문 폴백")
    pdf.numbered(5, "Docker API → 호스트 Ollama: http://host.docker.internal:11434")
    pdf.numbered(6, "RAG는 벡터DB 없이, 최근 에러 로그 몇 줄을 프롬프트에 붙이는 수준")
    pdf.body("하지 말 것: LangChain 풀스택, 자체 임베딩 클러스터, 여러 모델 A/B.")

    pdf.h2("9–10주  ·  Kafka(최소) + MLflow + CI + 모니터링 개념")
    pdf.muted("원본: MLflow 모델/실험 관리, GitHub Actions CI, 기본 모니터링 개념.")
    pdf.callout(
        "Kafka는 여기, 3~4일만",
        "새 주를 만들지 않는다. 배치 ETL과 SQLite/FastAPI는 유지하고, "
        "파일 읽기 앞에 topic 하나만 둔다.",
    )
    pdf.h3("9주 초 — Kafka 최소 구현")
    pdf.code_block(
        "test_access.log  →  producer  →  topic access-logs\n"
        "                              →  consumer  →  기존 LogParser + ETL  →  SQLite  →  FastAPI"
    )
    pdf.bullet("Compose에 Kafka 1개 (KRaft. ZooKeeper 없음)")
    pdf.bullet("topic 1개, partition 1개")
    pdf.bullet("producer / consumer 스크립트 각 1개")
    pdf.bullet("기존 LogParser, ETLModule 재사용. SQLite와 API는 그대로")
    pdf.body(
        "하지 말 것: Schema Registry, Kafka Streams, Flink, ksqlDB, "
        "Kafka를 Kubernetes에 올리기(Strimzi)."
    )

    pdf.h3("9주 후반 ~ 10주 — 원본 일정")
    pdf.bullet("MLflow: 요약 프롬프트·모델(gemma2:2b 등) 실험을 몇 건만 기록")
    pdf.bullet("GitHub Actions: pytest + Docker 이미지 빌드")
    pdf.bullet("모니터링 개념: API 헬스체크, 요청 수. Prometheus 연동은 11–12주")

    pdf.add_page()
    pdf.h2("11–12주  ·  Kubernetes + Terraform(IaC) + Helm + 문서")
    pdf.muted("원본: kind 배포, Prometheus/Grafana, README와 아키텍처 문서.")
    pdf.body(
        "이 2주의 목표: Compose로 돌리던 FastAPI를 kind에 올리고, "
        "그 상태를 Terraform으로 선언한다. 클라우드 클러스터는 만들지 않는다."
    )
    pdf.callout(
        "취업 공고에서 보이는 이름",
        "MLOps / Platform 공고는 Kubernetes + Helm + Terraform을 거의 같이 적는다. "
        "Terraform CLI는 로컬 실습에 무료. Helm은 '차트를 배포할 줄 안다'이지 "
        "차트를 처음부터 작성하라는 뜻이 아니다. kind는 EKS와 같은 API를 로컬에서 연습하는 도구다.",
    )
    pdf.h3("Helm을 넣으면 복잡해지나")
    pdf.bullet("helm install + values.yaml 몇 줄: Compose up과 비슷. 한다 (Prometheus 차트 1개)")
    pdf.bullet("FastAPI 차트를 직접 작성: YAML 템플릿이라 2주를 먹음. 안 함")
    pdf.bullet("terraform helm_release로 Strimzi: Helm+Terraform+CRD가 한 번에. 안 함")
    pdf.callout(
        "Gemini 제안과 이 문서의 차이",
        "Gemini는 OpenTofu + Helm + Strimzi를 한 번에 넣자고 했다. "
        "IaC 도구는 공고에 맞게 Terraform을 쓴다. "
        "Kafka는 9주 Compose에 두고, kind 위 Strimzi는 빼는다.",
    )
    pdf.h3("Compose ↔ 쿠버네티스 대응")
    pdf.code_block(
        "docker-compose.yml  service     →  Deployment + Service\n"
        "environment / DB_PATH           →  ConfigMap\n"
        "ports: \"8000:8000\"              →  Service + kubectl port-forward\n"
        "docker compose up               →  kubectl apply  다음에  terraform apply"
    )

    pdf.h3("11주 — 쿠버네티스 개념 + kind + YAML")
    pdf.body("객체를 손으로 만져본 뒤에 IaC를 붙인다. apply부터 시작하면 plan이 안 읽힌다.")
    pdf.bullet("Namespace: 이 프로젝트 리소스를 모아 두는 칸. ai-log-analyzer")
    pdf.bullet("Pod: 컨테이너가 도는 최소 단위. 직접 만들지 않고 Deployment가 만든다")
    pdf.bullet("Deployment: 복제 수, 이미지, 재시작. Compose service에 가장 가깝다")
    pdf.bullet("Service: 클러스터 안 고정 이름/포트. Pod IP가 바뀌어도 찾아준다")
    pdf.bullet("ConfigMap: DB_PATH 같은 설정을 코드와 분리")
    pdf.body("할 것:")
    pdf.numbered(1, "kind 설치, 클러스터 1개 (kind create cluster --name log-analyzer)")
    pdf.numbered(2, "FastAPI 이미지를 kind에 넣기 (kind load docker-image)")
    pdf.numbered(3, "YAML: k8s/namespace, configmap, deployment, service")
    pdf.numbered(4, "replicas는 1. SQLite는 파일이라 복제하면 데이터가 갈라진다")
    pdf.numbered(5, "kubectl apply -f k8s/ 후 port-forward로 /logs/stats 확인")
    pdf.numbered(6, "Ollama는 호스트에 둔다. 클러스터에 모델을 넣지 않는다")
    pdf.body(
        "하지 말 것: Ingress, HPA, PersistentVolume, Operator, Strimzi, "
        "Ollama를 클러스터에."
    )

    pdf.add_page()
    pdf.h3("12주 초 (2~3일) — Terraform (IaC)")
    pdf.body(
        "IaC: 원하는 상태를 파일로 남기고 apply한다. "
        "공고에 적힌 이름이 Terraform이다. 로컬 CLI는 무료이고, "
        "provider hashicorp/kubernetes도 오픈소스다. HCL은 OpenTofu와 같다."
    )
    pdf.code_block(
        "kind 클러스터 (kind CLI로 이미 만듦. terraform이 클러스터를 만들지 않음)\n"
        "        ↓ kubeconfig\n"
        "terraform apply  →  namespace / ConfigMap / Deployment / Service"
    )
    pdf.body("할 것:")
    pdf.numbered(1, "terraform/ 디렉터리. provider는 hashicorp/kubernetes 하나")
    pdf.numbered(2, "kubeconfig는 로컬 kind (kind-log-analyzer)")
    pdf.numbered(3, "11주 YAML과 같은 리소스만. 새 기능은 넣지 않는다")
    pdf.numbered(4, "terraform init → plan → apply → destroy 한 바퀴")
    pdf.numbered(5, "plan에 Deployment/Service가 보이는지 kubectl get pods로 확인")
    pdf.numbered(6, "노트: kubectl apply와 terraform apply가 같은 Kubernetes API를 친다")
    pdf.body(
        "하지 말 것: AWS/GCP, EKS/GKE, terraform으로 kind 생성, Helm provider, "
        "원격 state, Strimzi."
    )

    pdf.h3("12주 중 (하루) — Helm, 차트 하나만 설치")
    pdf.body("Helm = k8s용 apt/homebrew. 남이 만든 차트 + values.yaml로 설치한다.")
    pdf.bullet("helm repo add 후 Prometheus 커뮤니티 차트 하나 helm install")
    pdf.bullet("values.yaml에 리소스 제한 정도만. 풀 스택 커스터마이즈 아님")
    pdf.bullet("helm list / helm uninstall 한 바퀴")
    pdf.bullet("하지 말 것: FastAPI 차트 작성, kube-prometheus-stack, Strimzi, helm_release")
    pdf.bullet("개념만: GitOps(ArgoCD). 공고에 자주 나오지만 12주 구현은 아님")

    pdf.h3("12주 후반 — 관측 + 문서")
    pdf.bullet("FastAPI /metrics 하나 (요청 수)")
    pdf.bullet("README: Compose 경로 / kind+Terraform 경로")
    pdf.bullet("아키텍처: 파일 → (Kafka on Compose) → SQLite → API(kind) → LLM(호스트)")
    pdf.body("하지 말 것: Kafka를 kind에 재배포, 클라우드 모니터링 SaaS.")

    pdf.h2("주차별 산출물")
    pdf.bullet("1–2주: 파서 초안, Git 저장소")
    pdf.bullet("3–4주: src/parser.py, src/etl.py, src/logs.db")
    pdf.bullet("5–6주: api/log_db_to_api.py, docker/, api/test_api.py")
    pdf.bullet("7–8주: 요약 API, Ollama 연동, 간단한 RAG 프롬프트")
    pdf.bullet("9–10주: kafka producer/consumer, MLflow 실험 몇 건, GitHub Actions")
    pdf.bullet("11주: k8s/*.yaml, kind에 FastAPI 1개")
    pdf.bullet("12주: terraform/*.tf, Helm Prometheus 차트 1개, /metrics, README")

    pdf.h2("Kafka를 이 자리에 둔 이유")
    pdf.body(
        "3–4주의 파일 ETL과 5–6주의 Compose가 있어야 producer/consumer가 의미가 있다. "
        "7–8주는 Ollama·RAG에 집중한다. "
        "9주는 원래 실험 관리·CI·모니터링을 다루는 주라, "
        "로그를 이벤트로 흘리는 연습을 앞에 붙여도 원본 목표와 어긋나지 않는다. "
        "11–12주에 Kafka(Strimzi)를 올리면 kind와 IaC, 문서가 밀린다."
    )

    pdf.h2("Kubernetes / IaC를 이 자리에 둔 이유")
    pdf.body(
        "이미지가 있어야 kind에 올릴 수 있다. "
        "YAML로 객체를 만져본 뒤에 Terraform을 붙여야 plan이 읽힌다. "
        "Helm은 그 다음에 차트 하나만 설치하면, 공고에 적힌 세 이름이 모두 남는다."
    )

    pdf.h2("범위 한 줄")
    pdf.body(
        "Kafka: 로그 파일을 직접 읽던 자리를 topic으로 바꿀 뿐, 저장소와 API는 바꾸지 않는다. "
        "kind 위 Kafka(Strimzi)는 하지 않는다."
    )
    pdf.body(
        "Kubernetes / IaC: Compose의 FastAPI를 kind에 YAML로 올리고, "
        "같은 리소스를 Terraform으로 한 번 더 선언한다. "
        "Helm은 Prometheus 차트를 설치만 한다. 클라우드와 Strimzi는 없다."
    )

    pdf.ln(2)
    pdf.muted("원본 메모를 개정한 문서. 마크다운: docs/20260828/ai_mlops_study_roadmap_12weeks.md")

    pdf.output(str(OUT))
    print(f"Wrote {OUT} ({pdf.pages_count} pages)")
    try:
        PARENT_COPY.write_bytes(OUT.read_bytes())
        print(f"Copied {PARENT_COPY}")
    except OSError as exc:
        print(f"Skip parent copy ({PARENT_COPY}): {exc}")


if __name__ == "__main__":
    build()
