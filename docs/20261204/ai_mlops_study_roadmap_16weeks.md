# AI/MLOps + 인프라 통합 로드맵 (3차 개정, 16주)

목표: 인프라/ETL 경험을 기반으로 MLOps Engineer 또는 AI Platform Engineer로 전환  
프로젝트: `log-analyzer`  
기준일: 2026-12-04  
바탕: `docs/20261203/ai_mlops_study_roadmap_13weeks.md` (2차 개정) + 인프라 학습 계획(Ansible → Terraform → K8s, 서버 A, KVM, kubeadm, AWS/NCP). 1–8주 세부는 `docs/20260828/ai_mlops_study_roadmap_12weeks.md` 에서 가져왔다. 이전 파일은 모두 덮어쓰지 않는다.

## 왜 다시 고쳤나

2차 개정(13주)과 인프라 학습 계획은 도구가 같다(Ansible, Terraform, Kubernetes). 다른 것은 어디에 올리느냐다.

| 항목 | 2차 개정 (13주) | 인프라 학습 계획 | 3차 개정 (16주) |
|------|-----------------|------------------|-----------------|
| Ansible | 13주, Linux 서버에 Compose 배포 | 1순위, 맥북 → 서버 A(OL8.9) | 11주로 당김. 서버 A에 Compose + KVM 호스트 준비 |
| Terraform | 12주, kubernetes provider로 kind 위 리소스 | libvirt provider로 VM, AWS/NCP | 12주. libvirt로 Rocky 9 VM 3대 |
| Kubernetes | 11주, kind 1노드 | kubeadm, Rocky 9 VM 3대 | 13주. kubeadm 3노드. kind는 대체 경로 |
| 순서 | K8s → Terraform → Ansible | Ansible → Terraform → K8s | 서버를 먼저 만들어야 하므로 Ansible → Terraform → K8s |
| 클라우드 | 없음 | AWS/NCP 재학습 | 15주. 서버 A가 안 되면 12–13주의 대체 경로 |
| 네트워크 기초 | 없음 | 기초부터 | 11·12·15주에 나눠서 (서버 → libvirt → VPC) |
| 모델·MLflow | 10주 | 없음 | 그대로. K8s 위 서빙은 14주 |

결론: 따로 갈 이유가 없다. 인프라 계획이 2차 개정의 11–13주를 실제 서버 기준으로 깊게 바꾼다. 대신 kind보다 손이 많이 가서 3주 늘었다.

최종 포트폴리오 흐름:

```
access.log → Kafka → ETL → SQLite
                          ├─ 학습(IsolationForest) → MLflow 레지스트리
                          └─ FastAPI /logs /stats /summary /errors /anomaly

맥북(제어 노드) ──Ansible──▶ 서버 A (OL8.9, KVM 호스트)
                              ├─ docker compose: Kafka, MLflow
                              └─ Terraform(libvirt) ─▶ Rocky 9 VM 3대
                                                         └─ Ansible로 kubeadm 클러스터
                                                             └─ FastAPI(모델 서빙) + Prometheus(Helm)
클라우드 경로: 같은 구성을 Terraform(aws)로 EC2 위에 (15주)
```

## 버전 기준 (2026-12-04 확인)

| 구성 요소 | 정한 버전 | 근거 |
|-----------|-----------|------|
| Python (맥북·Docker·.venv) | 3.14 고정 | 프로젝트 결정 (Dockerfile python:3.14-slim) |
| ansible-core (맥북) | 2.22.x 고정 (>=2.22,<2.23) | 최신 GA(2026-11). 제어 노드 Python 3.13–3.15라 3.14가 들어간다. EOL 2028-05 |
| 대상 Python: 서버 A (OL8.9) | python3.11 (AppStream) | ansible-core 2.20 이상은 대상 Python 3.9+. OL8 기본 3.6은 안 됨. 시스템 3.6은 지우지 않는다 |
| 대상 Python: Rocky 9 VM | 기본 python3 (3.9) | 2.22 대상 범위 3.9–3.15 안. 다음 2.23에서 3.9가 빠질 수 있으니 그때 python3.12 설치로 |
| Kubernetes | 1.37 | 지원 중 1.37/1.36/1.35. 1.35는 2027-02-28 EOL |
| Terraform libvirt provider | dmacvicar/libvirt = 0.9.9 | v0.9.0에서 스키마가 바뀌어 0.7/0.8 예제는 안 돌아감. 버전 고정 |

같이 기억할 사실:

- K8s 1.35부터 kubelet 설정 `failCgroupV1` 기본값이 true라서 cgroup v1 노드에서는 kubelet이 뜨지 않는다 (KEP-5573). OL8은 기본이 cgroup v1이다 (Oracle 문서). 그래서 클러스터는 cgroup v2가 기본인 Rocky 9 VM에 올린다.
- 맥북의 Python 3.14와 대상 서버의 Python은 따로다. Ansible은 대상에서 `ansible_python_interpreter`로 지정한 인터프리터를 쓴다.
- AWS 비용(대체 구성 시간당 약 $0.17)은 아직 확인하지 않았다. 15주 시작 전에 서울 리전 기준으로 다시 계산한다.

출처: docs.ansible.com ansible-core support matrix, kubernetes.dev KEP-5573, kubernetes.io/releases/patch-releases, Oracle Linux 8 문서(cgroups v2, Python), github.com/dmacvicar/terraform-provider-libvirt releases

## 실습 환경 기준 (맥북 / 서버 A)

| 장비 | 사양 | 맡는 일 |
|------|------|---------|
| 맥북 (제어 노드) | Apple M1 Pro (arm64), 8코어, 16GB, macOS 27.0.1, 디스크 여유 213GB, Homebrew 7.0.19 | 코드 작성, Ansible·Terraform·kubectl 실행, Docker Desktop으로 Compose 개발 |
| 서버 A (KVM 호스트) | Oracle Linux 8.9, x86_64, 4코어, 16GB, `/home` 약 400GB (ian 기억 기준, 11주 첫날 확인) | Compose 스택(Kafka·MLflow), libvirt로 Rocky 9 VM 3대 |
| Rocky 9 VM × 3 | x86_64, cp 2 vCPU/4GB, worker 2 vCPU/3GB × 2 | kubeadm 클러스터 (K8s 1.37) |

### K8s 1.37을 이 환경에 맞추면

- 클러스터는 서버 A 위 Rocky 9 VM에서 돈다. OL8.9의 cgroup v1은 서버 A의 Docker·libvirt에만 해당하고 K8s와는 상관없다. 서버 A에서 cgroup v2로 바꿀 필요도 없다.
- Rocky 9 패키지 저장소는 마이너 버전별이다: `https://pkgs.k8s.io/core:/stable:/v1.37/rpm/`. kubelet·kubeadm·kubectl은 `dnf versionlock` 이나 `exclude`로 묶어서 `dnf update`가 버전을 올리지 않게 한다.
- 맥북 kubectl: `brew install kubernetes-cli`. kubectl은 API 서버와 마이너 버전 ±1까지 지원하므로 1.36–1.38이면 된다. brew가 1.39 이상으로 올리면 `kubectl version`으로 확인한다.
- 맥북은 arm64, VM은 x86_64다. 맥북에서 그냥 `docker build` 한 이미지는 arm64라서 VM의 파드가 `exec format error`로 죽는다. 클러스터용 이미지는 `docker buildx build --platform linux/amd64` 로 만들거나, GitHub Actions(amd64)에서 빌드해 GHCR에 push한다.
- Rocky 9 GenericCloud 이미지도 x86_64판을 받는다 (aarch64 아님).

### libvirt provider 0.9.9를 이 환경에 맞추면

- Terraform은 맥북에서 돈다. hashicorp 공식 tap으로 설치: `brew tap hashicorp/tap && brew install hashicorp/tap/terraform`.
- provider 0.9.9는 `darwin_arm64` 빌드가 있어서 M1에서 바로 받아진다. 맥북에 libvirt를 설치할 필요는 없다. provider가 libvirt API로 서버 A의 libvirtd와 직접 통신한다.
- 연결은 `qemu+ssh://ian@서버A/system?keyfile=/Users/LeeChangHwan/.ssh/id_ed25519&knownhosts=/Users/LeeChangHwan/.ssh/known_hosts`. 이 Go 구현은 `~/.ssh/config` 를 읽지 않으므로 키와 known_hosts를 URI에 적는다. 먼저 `ssh-keyscan 서버A >> ~/.ssh/known_hosts`. `~/.ssh/config` 를 써야 하면 `qemu+sshcmd://` (시스템 ssh 사용, 서버 A에 `nc` 필요).
- ssh 계정은 서버 A의 `libvirt` 그룹에 넣어야 `qemu:///system` 에 붙는다 (11주 `kvm_host` 역할).
- 0.9.x는 CPU 모드를 기본으로 정하지 않는다. `cpu = { mode = "host-passthrough" }` 를 꼭 넣는다. Rocky 9는 x86-64-v2 CPU 기능을 요구해서, 기본 CPU 모델로 뜨면 부팅 중에 멈출 수 있다.
- 메모리는 `memory_unit = "MiB"` 를 같이 적는다 (안 적으면 KiB).

### 서버 A 자원 나누기 (4코어 / 16GB / `/home` 400GB)

| 쓰는 곳 | vCPU | 메모리 | 디스크 |
|---------|------|--------|--------|
| cp VM | 2 | 4GB | 40GB |
| worker VM × 2 | 2씩 | 3GB씩 | 40GB씩 |
| 서버 A 자신 (OS, Kafka, MLflow, libvirtd) | 나머지 | 약 6GB | 나머지 |

- vCPU 합은 6으로 물리 4코어보다 많다(오버커밋). 실습 부하에서는 괜찮다. `kubeadm init` 은 control plane에 CPU 2개 이상을 요구하므로 cp는 2 vCPU 아래로 줄이지 않는다. 느리면 worker를 1 vCPU로 줄인다.
- 11주 첫날 `nproc`(스레드 수)와 `lscpu`의 `Thread(s) per core`를 보고, 하이퍼스레딩으로 8스레드면 오버커밋 걱정은 더 줄어든다.
- 디스크: OL 기본 설치는 `/` 가 작고 `/home` 이 크게 잡히는 경우가 많다. libvirt 기본 풀 `/var/lib/libvirt/images` 는 `/` 에 있으니, VM 디스크용 풀을 `/home/libvirt/images` 에 따로 만든다. `df -h / /home` 으로 먼저 확인.
- SELinux: `/home` 아래 이미지 경로는 라벨을 맞춰야 qemu가 읽는다. `sudo semanage fcontext -a -t virt_image_t "/home/libvirt/images(/.*)?"` 다음 `sudo restorecon -Rv /home/libvirt/images`. 이 두 줄은 11주 `kvm_host` 역할에 넣는다.
- Terraform에서는 이 경로로 `libvirt_pool`(type dir)을 하나 선언하고 볼륨을 거기에 만든다.
- Docker 데이터(`/var/lib/docker`)도 `/` 를 채울 수 있다. `/` 가 작으면 `/etc/docker/daemon.json` 의 `data-root` 를 `/home/docker` 로.

### OL8.9 서버 A에서 정할 것

- 커널 확인: `uname -r` 가 `el8uek` 이면 UEK, 아니면 RHCK.
- KVM 스택은 기본 `virt` 모듈을 쓴다: `sudo dnf module install virt` 다음 `sudo dnf install virt-install virt-viewer`. UEK·RHCK 둘 다 지원한다. Oracle 스택(`virt:kvm_utils3`, `ol8_kvm_appstream`)은 UEK R6/R7에서만 되고 더 새 버전이지만, 이 실습에는 필요 없다. 두 스택을 섞지 않는다.
- `dnf update` 를 하면 OL8의 latest 저장소를 따라 8.10이 된다. 실습 전에 업데이트할지 8.9에 머물지 한 번 정하고, Ansible 역할에 같은 방침을 넣는다.
- Docker Engine은 OL8을 공식 지원 목록에 두지 않는다. RHEL용 저장소로 설치하되 OL8 기본 `podman`·`buildah`·`runc` 와 충돌하므로 먼저 지운다. 막히면 Compose 대신 `podman-compose` 로 바꾸는 것도 선택지다.
- Ollama는 서버 A에서 끈다. VM 3대(10GB)와 Kafka·MLflow가 메모리를 나눠 쓴다. Ollama는 맥북(M1 Pro)에서 돌리고, 필요하면 `OLLAMA_HOST` 를 맥북 IP로.
- 서버 A의 대상 Python은 python3.11 (시스템 3.6은 그대로).

## 지금 위치

| 주차 | 내용 | 상태 |
|------|------|------|
| 1–2주 | Python / Git 기초 | 완료 |
| 3–4주 | 로그 파서 + ETL (SQLite) | 완료 |
| 5–6주 | FastAPI + Docker + pytest | 완료 |
| 7–8주 | Ollama 요약 / 에러 설명 | 완료 (2026-10-03) |
| 9주 | Kafka 최소 구성 | 진행 중. 1단계 완료, 2단계 producer 가이드 작성 |
| 10주 | 이상 탐지 모델 + MLflow + CI | 예정 |
| 11주 | Ansible + 서버 A 준비 + 네트워크 기초 | 예정 (신규, 2차 13주에서 당김) |
| 12주 | Terraform(libvirt) Rocky 9 VM 3대 | 예정 (신규) |
| 13주 | kubeadm 클러스터 + 앱 배포 | 예정 (개정, 2차 11주 kind 대체) |
| 14주 | Helm + 관측 + K8s 위 모델 서빙 | 예정 (개정) |
| 15주 | AWS(+NCP) 재학습 | 예정 (신규) |
| 16주 | 정리: README, 아키텍처, 면접 설명 | 예정 (신규) |

---

## 1–2주 — Python / Git 기초 (완료)

- 파서 클래스, TypedDict, 정규식, logging, 한 줄 실패 시 `ValueError`
- 파일 입출력: `parse_file` → `parse_lines` → `parse_line`
- Git 저장소, uv 가상환경, Cursor로 구조 파악·리팩터링 (`docs/parser/`)

## 3–4주 — 로그 파서 + ETL (완료)

- Apache Common Log 파서 (`etl/parser.py`)
- ETL (`etl/etl.py`, `etl/run.py`): Extract → Transform(DataFrame) → Load(SQLite)
- 샘플 `tests/fixtures/test_access.log` → `etl/logs.db` (`logs` 테이블)

## 5–6주 — FastAPI + Docker + pytest (완료)

- `api/log_db_to_api.py`: `GET /api/v1/logs`, `/logs/stats`, `/logs/stats-ip`
- `DB_PATH` 환경변수, Docker Compose, `api/test_api.py`
- 기록: `docs/fastapi/fastapi_guide.md`, `docs/20260822/worklog_20260822.md`

## 7–8주 — Ollama 요약 / 에러 설명 (완료)

- 호스트 Ollama(`gemma2:2b`)를 FastAPI에서 호출, `/logs/summary`, `/logs/errors`
- 컨테이너 → 호스트: `host.docker.internal:11434`, 연결 실패 시 503
- 기록: `docs/ollama/ollama_setup_guide.md`, `docs/20261003/worklog_20261003.md`

---

## 9주 — Kafka 최소 구성 (진행 중, 변경 없음)

| 단계 | 내용 | 담당 | 상태 |
|------|------|------|------|
| 1 | Compose에 Kafka(KRaft) 1대 + `access-logs` 토픽 | Claude | 완료 (PR #1) |
| 2 | producer: `test_access.log` → 토픽 | ian 작성, Claude 리뷰 | 가이드 완료 (PR #2), 작성 다음 |
| 3 | consumer: 토픽 → `LogParser` + `ETLModule` → `logs.db` | ian 작성, Claude 리뷰 | 예정 |
| 4 | 작업 기록 | Claude | 예정 |

하지 말 것: Schema Registry, Kafka Streams, 파티션 여러 개, Kafka를 K8s에.

## 10주 — 이상 탐지 모델 + MLflow + CI (변경 없음)

- 피처: `logs`를 분 단위로 집계 (요청 수, 4xx·5xx 비율, 고유 IP 수, 평균 size)
- 모델: scikit-learn `IsolationForest`. 합성 에러 폭주 구간을 얼마나 잡는지(재현율) 한 숫자로 평가
- MLflow: Compose에 서버 1개, 실행마다 파라미터·지표·모델 기록, 레지스트리 `log-anomaly` alias `champion`
- 서빙: `GET /api/v1/logs/anomaly`, `MLFLOW_TRACKING_URI`, 연결 실패 시 503, 가짜 모델 pytest 1개
- GitHub Actions: push 시 pytest + Docker 이미지 빌드

하지 말 것: 딥러닝, Feast, Kubeflow, 하이퍼파라미터 탐색 도구, Kafka 직결 실시간 추론.

---

## 11주 — Ansible + 서버 A 준비 + 네트워크 기초 (신규)

### 첫날: 전제 확인

```
grep -cE 'vmx|svm' /proc/cpuinfo   # 0보다 커야 KVM 가능
free -g                             # 16GB 근처인지
cat /etc/oracle-release; uname -r   # OL8.9, UEK/RHCK 확인
stat -fc %T /sys/fs/cgroup          # tmpfs=v1, cgroup2fs=v2 (서버 A는 v1이어도 됨)
```

안 되면 12–13주를 AWS 경로로 바꾼다 (아래 "대체 경로").

### 네트워크 기초 1부: 서버

- `ip addr`, `ip route`, `nmcli`, `ss -tlnp`, `firewall-cmd --list-all`
- IP·서브넷(CIDR)·게이트웨이·DNS가 각각 무엇인지, 맥북과 서버 A가 같은 대역이라는 뜻

### Ansible

1. 맥북: Python 3.14 uv 가상환경에 `ansible-core>=2.22,<2.23` (`uv tool install --python 3.14 'ansible-core>=2.22,<2.23'` 도 가능)
2. 서버 A: sudo 계정, 맥북 공개키 등록, `dnf install python3.11`
3. `ansible/inventory.ini`: 서버 A, `ansible_python_interpreter=/usr/bin/python3.11`
4. ad-hoc: `ansible all -m ping`, `-m setup`
5. 역할 3개: `docker`(Engine + compose 플러그인), `log_analyzer`(코드 복사, `.env` 템플릿, `docker compose up -d`, 변수 `kafka_advertised_host`), `kvm_host`(`virt` 모듈, virt-install, libvirtd, 사용자 libvirt 그룹)
6. firewalld: 8000(API), 9092(Kafka), 5000(MLflow)
7. 두 번째 실행에서 `changed=0` (멱등성)

하지 말 것: AWX, Vault, kubespray, 여러 인벤토리 그룹 고급 기능.

## 12주 — Terraform(libvirt)로 Rocky 9 VM 3대 (신규)

1. 맥북에 Terraform(hashicorp/tap), provider `dmacvicar/libvirt` = 0.9.9 (darwin_arm64), 연결 `qemu+ssh://` + `keyfile`·`knownhosts` 파라미터
2. Rocky 9 GenericCloud x86_64 qcow2를 base volume으로, VM 3대(cp 1, worker 2)를 backing volume으로. `cpu = { mode = "host-passthrough" }`
3. `libvirt_cloudinit_disk`로 사용자·SSH 키·고정 IP 주입
4. 네트워크 기초 2부: libvirt NAT 네트워크 하나(예: 192.168.100.0/24). NAT vs 브리지, DHCP vs 고정 IP, VM의 외부 경로
5. 사양(4코어/16GB 기준): cp 2 vCPU/4GB/40GB, worker 2 vCPU/3GB/40GB × 2 = 메모리 10GB. 남는 6GB로 서버 A의 Kafka·MLflow. 볼륨은 `/home/libvirt/images` 풀에. Ollama는 서버 A에서 끔
6. `init → plan → apply → destroy` 한 바퀴, `terraform.tfstate`가 무엇을 기억하는지
7. `output`으로 VM IP를 뽑아 13주 인벤토리로

하지 말 것: 원격 state 백엔드, 모듈 배포, Packer. 0.7/0.8용 블로그 예제 복사.

## 13주 — Ansible로 kubeadm 클러스터 + 앱 배포 (개정)

1. 역할 `k8s_common`: swap off, `overlay`·`br_netfilter`, sysctl, containerd(`SystemdCgroup = true`), kubeadm/kubelet/kubectl 1.37 (pkgs.k8s.io v1.37 저장소, 버전 고정), firewalld 포트
2. 역할 `k8s_control`: `kubeadm init`, CNI 하나(Calico 또는 Flannel), join 명령 저장
3. 역할 `k8s_worker`: `kubeadm join`
4. 맥북에 kubeconfig, `kubectl get nodes`
5. 이미지 전달: `--platform linux/amd64` 로 빌드해 GHCR push 또는 서버 A에 `registry:2`
6. 2차 11주 YAML(namespace, configmap, deployment, service) 적용. replicas 1(SQLite). `MLFLOW_TRACKING_URI`, `OLLAMA_HOST`는 서버 A IP
7. 2차 12주 Terraform 기본 과제: `hashicorp/kubernetes` provider로 같은 리소스 선언

자주 나는 문제(트러블슈팅 기록 대상): kubelet이 안 뜸(cgroup·swap), CoreDNS Pending(CNI 없음), 노드 NotReady(firewalld 포트), join 토큰 만료.

하지 말 것: HA control plane, Ingress, HPA, PV, Operator.

## 14주 — Helm + 관측 + K8s 위 모델 서빙 (개정)

- Prometheus 커뮤니티 차트 `helm install`, `values.yaml`은 리소스 제한 정도
- FastAPI `/metrics`: 요청 수 + `anomaly_ratio` 게이지 (드리프트 감시의 가장 작은 형태)
- `/anomaly` 파드가 서버 A의 MLflow 레지스트리 모델을 불러 서빙하는지 확인
- 선택: `hashicorp/helm` provider로 Prometheus 설치를 Terraform에 편입

하지 말 것: KServe·Seldon, GPU, Evidently 전체 도입.

## 15주 — AWS(+NCP) 재학습 (신규)

- AWS: IAM, VPC·서브넷·보안그룹(네트워크 기초 3부), EC2. Terraform `hashicorp/aws`로 12주와 같은 3노드, 13주 Ansible 역할 재사용
- 비용: 서울 리전 가격 재계산, 실습 끝마다 `terraform destroy`, 예산 알림
- NCP: 시간이 남을 때만. `NaverCloudPlatform/ncloud` provider로 VPC + 서버 1대

하지 말 것: EKS, 관리형 서비스 여러 개.

## 16주 — 정리 (신규)

- README: 배포 경로 셋 (Compose / 서버 A + KVM + kubeadm / AWS)
- 아키텍처 그림, 작업 기록, 면접용 "왜 이렇게 나눴나" 한 장

---

## 대체 경로

| 상황 | 대신 할 것 |
|------|-----------|
| vmx/svm = 0 또는 메모리 부족 | 12–13주를 AWS EC2 3대로 (15주 내용을 당김). 15주는 NCP 또는 정리 |
| 일정이 크게 밀림 | 13주를 kind로 (2차 11주 그대로), kubeadm은 이후로 |

## 역할 분담

- Claude: 인프라 설정(Compose, Ansible 역할, Terraform, kubeadm)을 설명과 함께 작성
- ian: 앱 코드(producer, consumer, `train.py`, `/anomaly`) 직접 작성, Claude 리뷰
- 미정: Ansible·Terraform 코드를 누가 쓸지

## 주차별 산출물

- 1–8주: `etl/`, `api/`, `docker/`, `docs/fastapi`, `docs/ollama`
- 9주: Compose Kafka, `etl/producer.py`, `etl/consumer.py`
- 10주: `ml/features.py`, `ml/train.py`, Compose MLflow, `/api/v1/logs/anomaly`, `.github/workflows/ci.yml`
- 11주: `ansible/` (inventory, site.yml, 역할 3개)
- 12주: `terraform/libvirt/*.tf`
- 13주: `ansible/` k8s 역할 3개, `k8s/*.yaml`, `terraform/k8s/*.tf`
- 14주: Helm Prometheus, `/metrics` (`anomaly_ratio`)
- 15주: `terraform/aws/*.tf`
- 16주: README, 아키텍처 그림

## 범위 한 줄

모델 하나(IsolationForest), 레지스트리 하나(MLflow), 클러스터 하나(서버 A KVM 위 kubeadm 3노드), 클라우드는 AWS 한 바퀴. EKS, KServe, 딥러닝은 없다.
