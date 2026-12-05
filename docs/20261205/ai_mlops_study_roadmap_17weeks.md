# AI/MLOps + 인프라 통합 로드맵 (4차 개정, 17주)

목표: 인프라/ETL 경험을 기반으로 MLOps Engineer 또는 AI Platform Engineer로 전환  
프로젝트: `log-analyzer`  
기준일: 2026-12-05  
바탕: `docs/20261204/ai_mlops_study_roadmap_16weeks.md` (3차 개정). 3차 파일은 그대로 두고 새로 적었다. 서버 A·libvirt·OL8.9 세부 메모는 3차 파일의 "실습 환경 기준"을 그대로 쓴다. 클라우드(AWS·NCP)는 쓰지 않고 모든 실습을 서버 A에서 한다 (2026-12-05 ian 결정).

## 한눈에: 무엇이 바뀌었나

| 항목 | 3차 개정 (16주) | 4차 개정 (17주) | 이유 |
|------|-----------------|-----------------|------|
| Ansible | 11주, 역할 3개 | 11주, 실무형으로 보강 | Ansible을 아직 써 본 적이 없다. 실무 구조(group_vars, Vault, lint, check 모드)로 처음부터 익힌다 |
| Terraform | 12주, VM 3대 | 12주, 실무형으로 보강 | 마찬가지. 모듈·변수 파일·state·plan 리뷰를 실무 방식으로 |
| 인프라 코드 작성 | 미정 | ian이 TODO 뼈대를 채움, Claude 리뷰 | producer·consumer에서 효과가 있었던 방식 |
| CI/CD | 10주 CI(pytest + 빌드)만 | 10주 CI + 14주 CD(GHCR → Helm 배포) + 인프라 코드 lint | 배포 자동화가 없으면 포트폴리오가 수동 배포에서 끝남 |
| 모니터링 | 14주 안에 Prometheus + anomaly_ratio 한 줄 | 15주 전체: Prometheus/Grafana + 데이터·모델 드리프트 | 운영 중인 모델을 감시하는 것이 MLOps의 절반 |
| 클라우드 | 15주 AWS(+NCP) | 없음. 16주는 서버 A 운영 심화 | 비용 없이 서버 A 한 대로. 업그레이드·백업·원격 state는 실무에서 더 자주 하는 일 |
| 전체 기간 | 16주 | 17주 (+1주) | 아래 "왜 17주인가" |

### 왜 17주인가

- Ansible과 Terraform을 줄이지 않고 각각 한 주씩 실무형으로 채운다. 처음 쓰는 도구라서 두 주를 하나로 합치면 "돌아가게만" 하고 끝난다.
- 대신 모니터링·드리프트를 독립된 한 주로 만들었다. 3차 개정의 14주(Helm + 관측 + 서빙)를 CI/CD 주와 모니터링 주로 나눈 셈이라 1주가 늘었다.
- 9주 Kafka는 3단계까지 끝났고(PR #7) 4단계 작업 기록만 남아 일정은 밀리지 않았다.
- 더 늘리지 않으려고 줄일 순서를 정해 둔다. 밀리면 16주 운영 심화를 3일로(etcd 백업·복구 + 원격 state만) 줄인다. Ansible·Terraform·CI/CD·드리프트는 줄이지 않는다.

최종 포트폴리오 흐름:

```
access.log → Kafka → ETL → SQLite
                          ├─ 학습(IsolationForest) → MLflow 레지스트리 (alias champion)
                          └─ FastAPI /logs /stats /summary /errors /anomaly /metrics

git push ─▶ GitHub Actions: lint(ansible·terraform) + pytest → amd64 이미지 → GHCR
                                         └─▶ (서버 A self-hosted runner) helm upgrade
맥북 ──Ansible──▶ 서버 A (OL8.9, KVM 호스트, Compose: Kafka·MLflow)
                    └─ Terraform(libvirt 모듈) ─▶ Rocky 9 VM 3대 ─▶ kubeadm K8s 1.37
                                                       ├─ log-analyzer (Helm 차트)
                                                       └─ Prometheus + Grafana (드리프트 대시보드·알림)
운영 심화(16주): Terraform state는 서버 A Postgres(pg backend), etcd 백업·복구, kubeadm 패치 업그레이드
```

## 17주 타임라인

| 주차 | 내용 | 단계 | 상태 |
|------|------|------|------|
| 1–2주 | Python / Git 기초 | 기초 | 완료 |
| 3–4주 | 로그 파서 + ETL (SQLite) | 기초 | 완료 |
| 5–6주 | FastAPI + Docker + pytest | 기초 | 완료 |
| 7–8주 | Ollama 요약 / 에러 설명 | 기초 | 완료 (2026-10-03) |
| 9주 | Kafka 최소 구성 | 데이터 | 진행 중. 1–3단계 완료, 4단계 작업 기록 남음 |
| 10주 | 이상 탐지 모델 + MLflow + CI | ML | 예정 (변경 없음) |
| 11주 | Ansible 실무형: 서버 A 구성 | 인프라 | 예정 (보강) |
| 12주 | Terraform 실무형: libvirt VM 3대 | 인프라 | 예정 (보강) |
| 13주 | Ansible로 kubeadm 클러스터 + 앱 배포 | 인프라 | 예정 |
| 14주 | CI/CD: GitHub Actions → GHCR → Helm 배포 | 운영 | 예정 (신규) |
| 15주 | 모니터링 + 드리프트 탐지 | 운영 | 예정 (신규) |
| 16주 | 서버 A 운영 심화: 업그레이드·백업·원격 state | 운영 | 예정 (개정: AWS 대신, 먼저 줄일 주차) |
| 17주 | 정리: README, 아키텍처, 면접 설명 | 정리 | 예정 |

## 버전 기준 (2026-12-05 확인)

| 구성 요소 | 정한 버전 | 근거 |
|-----------|-----------|------|
| Python (맥북·Docker·.venv·CI) | 3.14 고정 | 프로젝트 결정. CI의 `setup-python`도 3.14 |
| Kubernetes | 1.37 | 3차 개정에서 확인. 지원 중 1.37/1.36/1.35 |
| ansible-core (맥북) | 2.22.x | 3차 개정 그대로. 대상 Python: 서버 A 3.11, Rocky 9 기본 3.9 |
| Terraform libvirt provider | dmacvicar/libvirt = 0.9.9 | 3차 개정 그대로. 0.7/0.8 예제는 안 돌아감 |
| Terraform 원격 state (16주) | `pg` backend (서버 A Postgres) | 공식 문서: Postgres advisory lock으로 state 잠금 지원. `force-unlock`은 안 되지만 연결이 끊기면 잠금이 자동으로 풀린다 |
| kube-prometheus-stack (Helm) | 94.5.0 (2026-12-04 최신) | 15주 시작 때 그 시점 최신으로 한 번 고정하고 `--version`으로 박는다 |
| GitHub self-hosted runner | 서버 A(OL8.9, x64) | 공식 지원 목록에 Oracle Linux 8 이상, x64. 나가는 443만 필요 |
| Evidently | 쓰지 않음 (선택) | 최신 0.7.23의 PyPI 분류가 Python 3.13까지. 3.14 동작 미확인이라 드리프트는 scipy·numpy로 직접 계산 |

출처: docs.github.com (self-hosted runner 요구 사항·추가 문서), developer.hashicorp.com (pg backend), pypi.org/project/evidently, prometheus-community/helm-charts 릴리스. K8s·Ansible·libvirt는 3차 개정 출처.

## 서버 A 접속과 네트워크

| 항목 | 값 |
|------|----|
| 서버 A 주소 | 192.168.35.72 (맥북과 같은 LAN 192.168.35.0/24) |
| SSH 포트 | 10022 |
| VM 네트워크 (12주) | 192.168.100.0/24, 서버 A 안의 libvirt 네트워크. LAN 대역과 겹치지 않음 |

포트가 22가 아니라서 도구마다 따로 적어야 한다.

| 도구 | 적는 곳 |
|------|---------|
| ssh (맥북) | `~/.ssh/config` 에 `Host serverA` / `HostName 192.168.35.72` / `Port 10022` / `User ian` |
| Ansible | `hosts.ini` 에 `serverA ansible_host=192.168.35.72 ansible_port=10022` (ssh config를 읽으므로 위 설정만으로도 됨) |
| Terraform libvirt | URI에 포트를 직접: `qemu+ssh://ian@192.168.35.72:10022/system?keyfile=...&knownhosts=...`. 이 provider는 `~/.ssh/config` 를 읽지 않는다 |
| known_hosts | `ssh-keyscan -p 10022 192.168.35.72 >> ~/.ssh/known_hosts` (항목이 `[192.168.35.72]:10022` 형식으로 들어감) |
| 서버 A SELinux | 22가 아닌 sshd 포트는 `ssh_port_t` 에 등록돼 있어야 한다. 11주 1일에 `sudo semanage port -l` 결과에서 확인 |

맥북에서 VM(192.168.100.x)에 닿는 방법. kubectl·Ansible·브라우저(Grafana)가 모두 여기에 걸린다.

| 방법 | 설정 | 선택 |
|------|------|------|
| route 모드 + 맥북 정적 경로 | libvirt 네트워크를 NAT 대신 `route` 모드로. 맥북: `sudo route -n add -net 192.168.100.0/24 192.168.35.72`. 서버 A: IP 포워딩, firewalld에서 두 대역 사이 허용 | 추천. VM IP로 바로 접속, 네트워크 기초 2부 실습이 됨 |
| SSH 경유 | Ansible은 `ProxyJump serverA`, kubectl은 `ssh -L 6443:<cp IP>:6443 serverA` + kubeadm `certSANs` 에 127.0.0.1 | route가 막힐 때 대안. 설정이 적음 |

맥북의 정적 경로는 재부팅하면 사라진다. 12주에 스크립트 하나로 남긴다.

---

## 1–8주 (완료)

- 1–2주: 파서 클래스, TypedDict, 정규식, logging, uv 가상환경, Git (`docs/parser/`)
- 3–4주: Apache Common Log 파서 → ETL(Extract → Transform(DataFrame) → Load(SQLite)) → `etl/logs.db`
- 5–6주: `api/log_db_to_api.py` (`/logs`, `/stats`, `/stats-ip`), Docker Compose, pytest (`docs/fastapi/`)
- 7–8주: 호스트 Ollama(`gemma2:2b`) 연동 `/summary`, `/errors`, 연결 실패 시 503 (`docs/ollama/`)

## 9주 — Kafka 최소 구성 (진행 중, 변경 없음)

| 단계 | 내용 | 담당 | 상태 |
|------|------|------|------|
| 1 | Compose에 Kafka(KRaft) 1대 + `access-logs` 토픽 | Claude | 완료 (PR #1) |
| 2 | producer: `test_access.log` → 토픽 | ian 작성, Claude 리뷰 | 완료 (PR #6) |
| 3 | consumer: 토픽 → `LogParser` + `ETLModule` → `logs.db`, offset 기반 중복 제거 | ian 작성, Claude 리뷰 | 완료 (PR #7) |
| 4 | 작업 기록 | Claude | 남음 |

남겨 둔 숙제: producer 쪽 중복(메시지 key), Kafka 데이터 볼륨(`compose down` 시 사라짐).

## 10주 — 이상 탐지 모델 + MLflow + CI (변경 없음)

- 피처: `logs`를 분 단위로 집계 (요청 수, 4xx·5xx 비율, 고유 IP 수, 평균 size). `ml/features.py` 한 곳에서 만든다. 15주 드리프트 계산이 이 함수를 그대로 다시 쓴다
- 모델: scikit-learn `IsolationForest`. 합성 에러 폭주 구간을 얼마나 잡는지(재현율) 한 숫자로 평가
- MLflow: Compose에 서버 1개, 실행마다 파라미터·지표·모델 기록, 레지스트리 `log-anomaly` alias `champion`
- 학습 때 참조 분포 저장: 피처별 10구간 경계를 MLflow 아티팩트 `reference_bins.json`으로 남긴다 (15주 PSI 계산용)
- 서빙: `GET /api/v1/logs/anomaly`, `MLFLOW_TRACKING_URI`, 연결 실패 시 503, 가짜 모델 pytest 1개
- CI(`.github/workflows/ci.yml`): push·PR마다 Python 3.14로 pytest, Docker 이미지 빌드(push는 아직 안 함)

하지 말 것: 딥러닝, Feast, Kubeflow, 하이퍼파라미터 탐색 도구, Kafka 직결 실시간 추론.

---

## 11주 — Ansible 실무형: 서버 A 구성 (보강)

관점: 회사 저장소에 있을 법한 구조로 처음부터 만든다. Claude가 디렉터리와 TODO 뼈대를 주고, ian이 태스크를 채우고, Claude가 리뷰한다.

### 저장소 구조 (실무 기본형)

```
ansible/
  ansible.cfg              # inventory 경로, roles_path, 기본 옵션
  requirements.yml         # 컬렉션: ansible.posix, community.general, community.docker
  inventories/lab/
    hosts.ini              # [kvm_hosts] 서버 A
    group_vars/all.yml     # 공통 변수
    group_vars/kvm_hosts/
      vars.yml             # 평문 변수
      vault.yml            # ansible-vault 로 암호화 (예: runner 토큰, .env 비밀값)
  roles/
    common/  docker/  kvm_host/  log_analyzer/  gh_runner/
  site.yml                 # 역할을 묶는 플레이북
```

### 날짜별

| 날 | 할 일 | 실무 포인트 | 끝 조건 |
|----|-------|-------------|---------|
| 1일 | 서버 A 전제 확인, 네트워크 기초 1부, 맥북에 ansible-core 2.22, 키 등록, inventory + ad-hoc(ping, setup) | facts가 무엇이고 어디에 쓰이는지 | `ansible all -m ping` 성공 |
| 2일 | 역할 `common`(시간대, 패키지, firewalld, sudo 사용자), `docker`(Engine + compose 플러그인, podman 충돌 정리) | 모듈 우선, `shell`·`command`는 마지막 수단. handler로 재시작 | `--check --diff` 로 미리 보고 실행 |
| 3일 | 역할 `kvm_host`(virt 모듈, libvirtd, libvirt 그룹, `/home/libvirt/images` 풀 + SELinux 라벨) | `when`, `notify`, 변수 우선순위(defaults < group_vars) | 두 번째 실행 `changed=0` |
| 4일 | 역할 `log_analyzer`(코드 배포, `.env` Jinja2 템플릿, Compose up), 비밀값은 `vault.yml` | ansible-vault, `no_log: true`, 템플릿 | 맥북에서 8000/9092/5000 접속 |
| 5일 | 역할 `gh_runner`(14주용 runner 설치만), 태그(`--tags docker`), `ansible-lint` 통과, 작업 기록 | 태그로 부분 실행, lint 규칙 읽기 | lint 경고 0, 기록 완료 |

선택(시간이 남으면): Molecule로 `common` 역할 하나 테스트. 컨테이너 드라이버가 OL8 대상과 다른 점을 기록.

하지 말 것: AWX/AAP, kubespray, 동적 인벤토리 플러그인(12주 Terraform output으로 충분), 직접 만든 모듈.

## 12주 — Terraform 실무형: libvirt VM 3대 (보강)

관점: VM 3대를 "한 번 만들고 끝"이 아니라 바꾸고, 리뷰하고, 지웠다가 다시 만들 수 있게 한다. 마찬가지로 ian이 TODO 뼈대를 채운다.

### 저장소 구조

```
terraform/
  modules/
    libvirt_vm/            # VM 1대: volume + cloud-init + domain (variables.tf, main.tf, outputs.tf)
  envs/
    lab/
      versions.tf          # required_version, libvirt = 0.9.9 고정
      providers.tf         # qemu+ssh://...?keyfile=...&knownhosts=...
      main.tf              # pool, network, base image, module "cp", module "worker" (for_each)
      variables.tf
      lab.auto.tfvars      # 노드 사양·IP (git 포함). 비밀값은 넣지 않음
      outputs.tf           # 노드 IP → Ansible 인벤토리 파일 생성
```

### 날짜별

| 날 | 할 일 | 실무 포인트 | 끝 조건 |
|----|-------|-------------|---------|
| 1일 | 설치(hashicorp/tap), provider 연결, pool·network 리소스만 | `fmt`, `validate`, `plan`을 읽는 법(+, ~, -/+) | pool·network `apply` |
| 2일 | base volume + VM 1대(cloud-init: 사용자·키·고정 IP), `host-passthrough` | 리소스 의존 관계, `depends_on`이 필요 없는 이유 | VM 1대 SSH |
| 3일 | 1대짜리를 `modules/libvirt_vm`으로 추출, `for_each`로 worker 2대 | 모듈 입력·출력, `count` 대신 `for_each`(이름 고정) | 3대 부팅, 이름·IP 고정 |
| 4일 | state 실습: `state list/show`, 리소스 하나를 손으로 지운 뒤 `plan`으로 드리프트 확인, `terraform import` 또는 `moved` 블록 하나 | state가 실제와 어긋날 때 어떻게 보이나 | 드리프트를 plan으로 설명 |
| 5일 | `outputs.tf` → `local_file`로 13주 인벤토리 생성, `destroy` → `apply` 재현, `.terraform.lock.hcl` 커밋, 작업 기록 | lock 파일과 버전 고정, tfstate는 git에 넣지 않음 | 다시 만들어도 같은 IP |

libvirt 네트워크는 아래 "서버 A 접속과 네트워크"의 route 모드로 만든다 (네트워크 기초 2부). 3차 개정의 함정 메모는 그대로: libvirt URI에 `keyfile`·`knownhosts`, `memory_unit = "MiB"`, `cpu = { mode = "host-passthrough" }`, 이미지는 x86_64 GenericCloud.

state 백엔드: 이 주는 로컬 state. 원격 state(서버 A Postgres)는 16주에 옮긴다. 로컬 `terraform.tfstate`는 맥북에만 두고 `.gitignore`에 넣는다.

하지 말 것: Terraform Cloud, Terragrunt, Packer, 0.7/0.8용 블로그 예제 복사.

## 13주 — Ansible로 kubeadm 클러스터 + 앱 배포

1. 인벤토리: 12주 Terraform이 만든 파일을 그대로 사용 (`[k8s_control]`, `[k8s_workers]`)
2. 역할 `k8s_common`: swap off, `overlay`·`br_netfilter`, sysctl, containerd(`SystemdCgroup = true`), kubeadm/kubelet/kubectl 1.37 (pkgs.k8s.io v1.37 저장소, versionlock), firewalld 포트
3. 역할 `k8s_control`: `kubeadm init`, CNI 하나(Calico 또는 Flannel), join 명령을 fact로 넘김
4. 역할 `k8s_worker`: `kubeadm join` (이미 join된 노드는 건너뛰도록 멱등 처리)
5. 맥북에 kubeconfig, `kubectl get nodes` 3대 Ready
6. 이미지: `docker buildx build --platform linux/amd64` 로 만들어 GHCR에 수동 push (14주에 자동화)
7. 앱 YAML(namespace, configmap, deployment, service) 적용. replicas 1(SQLite). `MLFLOW_TRACKING_URI`, `OLLAMA_HOST`는 서버 A·맥북 IP
8. `/anomaly` 파드가 서버 A MLflow 레지스트리의 `champion` 모델을 불러오는지 확인
9. 처음부터 다시: `terraform destroy` → `apply` → `ansible-playbook site.yml` 한 번으로 클러스터가 다시 서는지 (실무에서 가장 값진 확인)

트러블슈팅 기록 대상: kubelet이 안 뜸(cgroup·swap), CoreDNS Pending(CNI 없음), 노드 NotReady(firewalld), join 토큰 만료, `exec format error`(arm64 이미지).

하지 말 것: HA control plane, Ingress, HPA, PV, Operator.

## 14주 — CI/CD: GitHub Actions → GHCR → Helm 배포 (신규)

### 흐름

```
PR        → ci.yml : ruff + pytest(3.14) + 이미지 빌드
                     ansible-lint + terraform fmt -check / validate   (인프라 코드도 리뷰 대상)
main push → cd.yml : 빌드(linux/amd64) → ghcr.io/temponic4450/log-analyzer:<git sha>
                   → deploy 잡(runs-on: self-hosted, 서버 A)
                       helm upgrade --install log-analyzer ./helm/log-analyzer \
                         --set image.tag=<git sha> --wait --atomic
                   → 실패하면 --atomic 이 이전 리비전으로 되돌림
```

### 할 일

1. Helm 차트 `helm/log-analyzer`: 13주 YAML을 템플릿으로 옮김. 값은 `image.tag`, `mlflowUri`, `ollamaHost` 정도
2. `ci.yml` 보강: ruff, pytest, 빌드 + ansible-lint, `terraform fmt -check`, `terraform validate`. `plan`은 서버 A에 닿아야 해서 CI에서는 하지 않고, PR 본문에 로컬 plan 결과를 붙이는 규칙으로
3. `cd.yml`: `docker/build-push-action`으로 amd64 이미지, 태그는 git sha(`latest` 안 씀). `GITHUB_TOKEN`의 `packages: write`로 GHCR push
4. 배포 잡: 11주에 설치한 서버 A runner가 `helm upgrade --atomic`. 서버 A와 클러스터 VM은 같은 NAT 대역이라 바로 닿는다
5. 롤백 연습: 일부러 깨진 이미지를 배포해 `--atomic`이 되돌리는지, `helm history`·`helm rollback`
6. 모델 배포는 코드 배포와 분리: MLflow에서 `champion` alias를 바꾼 뒤 `workflow_dispatch`로 `kubectl rollout restart` 만. "코드 버전 = 이미지 sha, 모델 버전 = MLflow alias"

### 보안: 저장소를 private로 전환 (결정)

GitHub 문서는 self-hosted runner를 private 저장소에서만 쓰라고 권한다. public 저장소에서는 fork에서 보낸 PR의 워크플로가 서버 A runner에서 돌 수 있다.

| 선택지 | 내용 | 결정 |
|--------|------|------|
| A. 저장소를 private로 | runner 그대로. 17주에 공개할 때 runner를 지우고 public으로 | 선택 (2026-12-05, ian) |
| B. public 유지 + 풀 방식 | runner 없이 서버 A의 systemd 타이머가 GHCR 최신 sha를 보고 `helm upgrade` | 보류 |

private로 바꾸면 달라지는 것 (2026-12-05 GitHub 문서 확인):

- GitHub-hosted runner(ci·cd 빌드)는 Free 플랜에서 월 $12 상당까지 무료. Linux 2코어 기준 약 2,000분. 이 프로젝트 규모면 충분하다
- self-hosted runner(서버 A 배포 잡)는 지금 무료. 2026-03부터 분당 과금하려던 계획은 GitHub가 연기했다. 14주 시작 때 다시 확인
- GHCR 이미지 저장·전송은 지금 무료. 다만 Actions 아티팩트와 일반 Packages는 합쳐서 500MB라 `upload-artifact`는 보존 기간을 짧게
- GHCR 패키지 공개 범위는 저장소와 따로다. 클러스터가 이미지를 받으려면 `imagePullSecrets`(읽기 전용 PAT)가 필요하다

하지 말 것: Argo CD·Flux(클러스터 메모리 여유 없음, 이후 과제), 여러 환경(dev/stg/prod), 이미지 서명.

## 15주 — 모니터링 + 드리프트 탐지 (신규)

### 무엇을 보나

| 종류 | 지표 | 어디서 |
|------|------|--------|
| 서비스 | 요청 수, 지연(히스토그램), 5xx 비율 | FastAPI `/metrics` (`prometheus-client`) |
| 클러스터 | 노드 CPU·메모리, 파드 재시작 | kube-prometheus-stack 기본 (node-exporter, kube-state-metrics) |
| 데이터 드리프트 | 피처별 PSI (최근 1시간 vs 학습 참조 분포) | `ml/drift.py` → 게이지 `feature_psi{feature=...}` |
| 모델 드리프트 | `anomaly_ratio` (최근 1시간 이상 판정 비율), 점수 평균 | `/anomaly` 결과 → 게이지 |

### 할 일

1. `helm install` kube-prometheus-stack (버전 고정). 작은 클러스터라 `values.yaml`에서 Prometheus 보존 2일, requests/limits, Alertmanager 1개
2. FastAPI에 `/metrics`, `ServiceMonitor`로 수집
3. `ml/drift.py`: 10주 `features.py`로 최근 1시간 피처를 만들고 `reference_bins.json`과 PSI 계산, scipy KS 검정 p값도 함께. 10분마다 CronJob
4. 기준선: PSI 0.1 미만 안정, 0.1–0.25 주의, 0.25 이상 드리프트 (업계 관행 값. 이 데이터에 맞는지는 실험으로 확인)
5. 실험: 5xx 비율·IP 분포를 바꾼 합성 로그를 producer로 흘려 PSI와 `anomaly_ratio`가 오르는지 Grafana에서 확인
6. Grafana 대시보드 1장(서비스 / 데이터 / 모델 세 줄), 알림 규칙 2개(5xx 비율, PSI > 0.25)
7. 대응은 사람이 결정: 알림 → 재학습 워크플로(`workflow_dispatch`) → MLflow 지표 비교 → alias 변경 → 14주 모델 배포

자원 메모: worker는 3GB씩이다. 모니터링 스택이 무거우면 12주 `lab.auto.tfvars`에서 worker 메모리를 올리고 `apply`(Terraform으로 사양을 바꾸는 실습이 된다), 또는 서버 A Compose 쪽을 줄인다.

하지 말 것: Evidently 전체 도입, 자동 재학습 루프, Loki·Tempo, 장기 저장소.

## 16주 — 서버 A 운영 심화 (개정: AWS 대신, 먼저 줄일 주차)

관점: 클라우드를 쓰지 않는 대신, 실무에서 클러스터를 맡으면 바로 하게 되는 일을 서버 A에서 한 바퀴 돈다. 비용은 0원이다.

| 날 | 할 일 | 끝 조건 |
|----|-------|---------|
| 1일 | Terraform 원격 state: 서버 A Compose에 Postgres 추가(Ansible 역할 수정), `backend "pg"`, `terraform init -migrate-state`. 두 터미널에서 동시에 `apply`해서 잠금 확인 | 맥북에 로컬 tfstate가 없어도 `plan` 동작 |
| 2일 | etcd 백업·복구: `etcdctl snapshot save`를 CronJob 또는 Ansible로 정기화, 네임스페이스 하나를 지운 뒤 스냅샷으로 복구 | 지운 리소스가 돌아옴 |
| 3일 | kubeadm 패치 업그레이드(1.37.x → 최신 1.37.y): cp 먼저, worker는 `drain` → 업그레이드 → `uncordon` | 앱이 끊기지 않고 3대 모두 새 버전 |
| 4일 | 장애 연습: worker 1대 `virsh destroy`, 파드 재배치 확인, Terraform `apply`로 노드 재생성 + Ansible로 다시 join | 노드 3대 복구, Grafana에 장애 구간이 보임 |
| 5일 | MLflow 백엔드도 Postgres로 옮기기(선택), 운영 작업 기록(런북 형식) | 런북 3개: 백업·복구, 업그레이드, 노드 교체 |

하지 말 것: 마이너 버전 업그레이드(1.37 → 1.38)는 새 버전이 나와 있고 시간이 남을 때만. Velero, 외부 etcd.

이후 과제(로드맵 밖): AWS·NCP. 12주 Terraform 모듈 구조를 `envs/aws/`로 옮기면 되도록 만들어 둔다.

## 17주 — 정리

- README: 배포 경로 둘 (맥북 Compose / 서버 A + KVM + kubeadm + CI/CD)과 운영 런북, 모니터링 화면 캡처
- 아키텍처 그림, 작업 기록 모음, 저장소 public 재전환(서버 A runner 먼저 삭제)
- 면접용 한 장: 왜 Kafka를 넣었나, Ansible·Terraform 역할을 어떻게 나눴나, 코드와 모델 배포를 왜 나눴나, 드리프트를 누가 어떻게 판단하나, 장애를 어떻게 되돌리나

---

## 대체 경로

| 상황 | 대신 할 것 |
|------|-----------|
| vmx/svm = 0 (서버 A에서 KVM 불가) | VM 없이 서버 A 한 대에 kind 3노드. 단 OL8 기본 cgroup v1에서는 K8s 1.37 kubelet이 뜨지 않으므로 먼저 커널 인자로 cgroup v2 전환. 12주 Terraform은 `kreuzwerker/docker` provider로 대체 |
| 서버 A 메모리 부족 | worker를 1대로 줄여 2노드 클러스터 |
| 일정이 크게 밀림 | 16주를 3일로, 그다음 13주를 kind로 |

## 역할 분담

| 영역 | Claude | ian |
|------|--------|-----|
| Ansible·Terraform (11–13주) | 디렉터리 구조, TODO 뼈대, 설명, 리뷰 | 태스크·리소스 직접 작성, 실행, 트러블슈팅 기록 |
| 앱·ML (`train.py`, `/anomaly`, `drift.py`, `/metrics`) | TODO 뼈대, 리뷰 | 직접 작성 |
| CI/CD 워크플로, Helm 차트 | 뼈대, 리뷰 | 잡 단계 채우기, 롤백 실험 |
| 모니터링 스택 `values.yaml` | 작성과 설명 | 대시보드·알림 규칙 |
| 작업 기록 | 주차마다 작성 | 확인 |

## 주차별 산출물

| 주차 | 산출물 |
|------|--------|
| 9주 | Compose Kafka, `etl/producer.py`, `etl/consumer.py`, 작업 기록 |
| 10주 | `ml/features.py`, `ml/train.py`, Compose MLflow, `/anomaly`, `ci.yml` |
| 11주 | `ansible/` (ansible.cfg, inventories/lab, vault, 역할 5개, site.yml) |
| 12주 | `terraform/modules/libvirt_vm`, `terraform/envs/lab`, 생성된 인벤토리 |
| 13주 | `ansible/` k8s 역할 3개, `k8s/*.yaml`, 처음부터 재구축 기록 |
| 14주 | `helm/log-analyzer/`, `cd.yml`, 인프라 lint, 롤백 기록 |
| 15주 | kube-prometheus-stack `values.yaml`, `/metrics`, `ml/drift.py`, Grafana 대시보드 JSON, 알림 규칙 |
| 16주 | pg backend 설정, etcd 백업 CronJob, 런북 3개 |
| 17주 | README, 아키텍처 그림, 면접 한 장 |

## 범위 한 줄

모델 하나(IsolationForest), 레지스트리 하나(MLflow), 클러스터 하나(kubeadm 3노드), 배포 파이프라인 하나(Actions → GHCR → Helm), 대시보드 하나(Grafana), 인프라 코드는 실무 구조로(Ansible 역할 + Terraform 모듈). 클라우드(AWS·NCP), EKS, KServe, Argo CD, 딥러닝은 없다. 모든 실습은 서버 A 한 대에서 비용 없이 한다.
