# Terraform 입문 가이드 — log-analyzer 12주차 기준

대상: Terraform 을 처음 쓰는 엔지니어 (Ansible 11주차를 마친 상태)  
기준: Terraform CLI 1.17.x (맥북), provider `dmacvicar/libvirt` 0.9.9, 서버 A = OL8.9 KVM 호스트(192.168.35.72:10022), AWS 없음, 로드맵 v4(17주) 12·16주차  
읽는 법: 1장 그림으로 전체를 잡고, 2장 용어, 3장 작업 흐름과 state, 4–5장에서 12주차에 만들 `terraform/` 폴더와 연결한다. 7장 명령어는 옆에 두고 쓴다.  
함께 볼 문서: `docs/ansible/ansible_guide.md`, `docs/20261205/ai_mlops_study_roadmap_17weeks.md` §12주, "서버 A 접속과 네트워크"

---

## 1. 한 장 요약

![전체 구조: 맥북의 Terraform 이 libvirt provider 로 서버 A 위에 VM 3대를 만든다](assets/terraform_big_picture.png)

- Terraform 은 **IaC(Infrastructure as Code) provisioning 도구**다. "VM 3대, 네트워크 1개, 디스크 풀 1개가 있어야 한다" 를 HCL 코드로 적으면, 지금 있는 것과 비교해 **만들기/바꾸기/지우기 계획(plan)** 을 세우고 실행(apply)한다.
- Terraform 자체는 클라우드·하이퍼바이저를 모른다. **provider** 플러그인이 실제 API 를 부른다. 이 프로젝트는 AWS 대신 서버 A 의 **libvirt(KVM)** 를 쓰므로 provider 는 `dmacvicar/libvirt` 다. 맥북 → SSH(10022) → 서버 A 의 libvirtd.
- Terraform 은 자기가 만든 것을 **state 파일(terraform.tfstate)** 에 기록한다. 다음 plan 은 "코드 vs state vs 실제" 를 비교한다. state 를 잃으면 Terraform 은 자기가 만든 VM 을 모르게 된다. 그래서 state 관리가 실무의 핵심이다.

### Ansible 과 무엇이 다른가

| 항목 | Terraform | Ansible |
|---|---|---|
| 주 용도 | 자원을 **만들고 지움** (VM, 네트워크, 디스크) | 만들어진 서버 **안을 설정** (패키지, 파일, 서비스) |
| 방식 | 선언형 + **state 파일** 로 차이 계산 | 선언형 모듈, state 파일 없음 (매번 현재 상태를 조회) |
| 언어 | HCL (`.tf`) | YAML (playbook) |
| 지우기 | 코드에서 빼면 plan 에 `-` 로 나와 지움 | 코드에서 빼도 서버에서는 안 지워짐 (`state: absent` 를 써야 함) |
| 이 프로젝트 | 12주: 서버 A 위 VM 3대 | 11주: 서버 A 구성, 13주: VM 안에 kubeadm |

![11–13주 연결: Ansible → Terraform → Ansible](assets/iac_pipeline.png)

## 2. 핵심 용어

| 용어 (English) | 뜻 | 12주차에서 |
|---|---|---|
| HCL | HashiCorp Configuration Language, `.tf` 파일 문법 | `envs/lab/*.tf` |
| Provider | 실제 API 를 부르는 플러그인 | `dmacvicar/libvirt` 0.9.9 |
| Resource | 만들고 관리할 대상 하나 | `libvirt_pool`, `libvirt_network`, `libvirt_volume`, `libvirt_cloudinit_disk`, `libvirt_domain`(=VM) |
| Data source | 만들지 않고 **읽기만** 하는 대상 | (필요 시) 이미 있는 자원 조회 |
| Variable / tfvars | 입력값 / 그 값을 담은 파일 | `variables.tf`, `lab.auto.tfvars`(노드 사양·IP) |
| Output | 실행 결과로 내보내는 값 | 노드 IP → 13주 인벤토리 |
| Local value | 파일 안에서 쓰는 계산값 (`locals {}`) | 노드 목록 map |
| Module | `.tf` 묶음을 함수처럼 재사용 | `modules/libvirt_vm` (VM 1대) |
| `for_each` / `count` | 같은 자원 여러 개 | worker 2대는 `for_each` (이름 기준이라 중간을 빼도 번호가 밀리지 않음) |
| State | Terraform 이 아는 "지금 있는 것" 기록 | 로컬 `terraform.tfstate` (git 제외), 16주에 Postgres `pg` backend |
| Backend | state 를 어디에 둘지 | 12주 local → 16주 pg (state locking 지원) |
| Lock file | provider 버전·해시 고정 `.terraform.lock.hcl` | git 에 **커밋** |
| Plan | 바뀔 내용 미리 보기 | `+` 생성, `~` 수정, `-` 삭제, `-/+` 지우고 다시 |
| Drift | 코드/state 와 실제가 어긋난 상태 | 4일차: VM 하나를 virsh 로 지우고 plan 으로 확인 |
| Import / `moved` | 이미 있는 자원을 state 로 들이기 / 이름 바꾸기 | 4일차 실습 하나 |
| cloud-init | VM 첫 부팅 때 사용자·SSH 키·IP 설정 | `libvirt_cloudinit_disk` 로 주입 |

## 3. 작업 흐름과 state

![init → plan → apply → destroy, plan 이 비교하는 세 가지](assets/terraform_workflow.png)

- **plan 은 반드시 읽는다.** 특히 `-/+`(replace) 는 VM 을 지우고 다시 만든다는 뜻이다. libvirt provider 0.9.8 부터 네트워크는 `autostart` 외 어떤 속성을 바꿔도 replace 된다. 네트워크가 바뀌면 그 위 VM 도 영향을 받는다.
- **state 규칙**: git 에 넣지 않는다(`.gitignore`), 손으로 고치지 않는다(`terraform state` 명령 사용), 두 사람이 동시에 apply 하지 않는다(16주 원격 backend 의 lock 이 이걸 막는다).
- **`depends_on` 은 거의 필요 없다.** `pool = libvirt_pool.lab.name` 처럼 다른 자원의 속성을 참조하면 Terraform 이 순서를 스스로 안다(implicit dependency).

## 4. 12주차에 만들 terraform/ 폴더

```
terraform/
  modules/
    libvirt_vm/              # VM 1대 = volume(base 이미지 복제) + cloud-init + domain
      variables.tf           #   name, vcpu, memory_mib, disk_gib, ip, ssh_pubkey …
      main.tf
      outputs.tf             #   ip, name
  envs/
    lab/
      versions.tf            # required_version, required_providers (libvirt = "0.9.9")
      providers.tf           # uri = "qemu+ssh://…:10022/system?keyfile=…&knownhosts=…"
      main.tf                # pool, network(route 모드), base volume, module "cp", module "worker"(for_each)
      variables.tf
      lab.auto.tfvars        # 노드 사양·IP (git 포함, 비밀값 없음)
      outputs.tf             # 노드 IP → local_file 로 13주 Ansible 인벤토리 생성
      .terraform.lock.hcl    # init 이 만듦 → 커밋
      terraform.tfstate      # apply 가 만듦 → git 제외 (맥북에만)
```

`envs/<환경>` + `modules/` 는 실무 기본형이다. 나중에 `envs/prod` 를 추가해도 모듈은 그대로 쓴다.

### 코드 생김새 (개략)

아래는 구조를 보여 주는 스케치다. libvirt provider 0.9 는 0.7/0.8 과 스키마가 크게 다르다(0.9.0 에서 libvirt XML 구조를 따르도록 다시 썼다). 블로그의 0.7/0.8 예제는 복사하지 말고, 정확한 속성은 12주 1일에 registry 문서로 확인한다.

```hcl
# versions.tf
terraform {
  required_version = "~> 1.17"
  required_providers {
    libvirt = { source = "dmacvicar/libvirt", version = "0.9.9" }
  }
}

# providers.tf — 이 provider 는 ~/.ssh/config 를 읽지 않는다. 포트·키를 URI 에 직접
provider "libvirt" {
  uri = "qemu+ssh://ian@192.168.35.72:10022/system?keyfile=/Users/…/.ssh/id_ed25519_lab&knownhosts=/Users/…/.ssh/known_hosts"
}

# envs/lab/main.tf — 모듈을 for_each 로 부르는 모양
module "worker" {
  source     = "../../modules/libvirt_vm"
  for_each   = var.workers            # { "k8s-w1" = { ip = "192.168.100.11" }, … }
  name       = each.key
  ip         = each.value.ip
  base_volume_id = libvirt_volume.base.id   # 참조 → 순서 자동
}

# modules/libvirt_vm/main.tf — domain(=VM) 의 0.9 스타일 (README 예제 기준)
resource "libvirt_domain" "this" {
  name        = var.name
  type        = "kvm"
  memory      = var.memory_mib
  memory_unit = "MiB"
  vcpu        = var.vcpu
  os  = { type = "hvm", type_arch = "x86_64", type_machine = "q35" }
  cpu = { mode = "host-passthrough" }
  # 디스크·네트워크·cloud-init 연결은 devices 블록 (registry 문서 확인)
}
```

## 5. 서버 A 에서 알아 둘 것 (함정 메모)

| 항목 | 내용 |
|---|---|
| 준비 | 11주차 `kvm_host` 역할: libvirt 설치·libvirtd 시작, `ansible`/`ian` 을 libvirt 그룹에, 풀 경로 `/home/libvirt/images` |
| URI | `qemu+ssh://<user>@192.168.35.72:10022/system?keyfile=…&knownhosts=…` . `~/.ssh/config` 의 Host 별칭은 안 먹는다 |
| known_hosts | `ssh-keyscan -p 10022 192.168.35.72 >> ~/.ssh/known_hosts` (항목이 `[192.168.35.72]:10022` 형식) |
| 메모리 단위 | `memory_unit = "MiB"` 를 꼭 적는다 (기본 단위 착각 방지) |
| CPU | `host-passthrough` (중첩 가상화·성능) |
| 이미지 | x86_64 **GenericCloud** qcow2 (cloud-init 포함). 서버 A 는 x86_64, 맥북은 arm64 이므로 맥북에서 만든 이미지를 쓰지 않는다 |
| 네트워크 | 192.168.100.0/24, **route 모드** (LAN 192.168.35.0/24 와 겹치지 않음). 맥북에 `sudo route -n add -net 192.168.100.0/24 192.168.35.72` (재부팅 시 사라짐 → 스크립트로) |
| 방화벽 | 서버 A 는 firewalld 를 쓰지 않기로 했다. 라우팅은 IP 포워딩(`net.ipv4.ip_forward=1`)만 확인 |
| SELinux | 서버 A 는 Disabled 유지 (라벨 작업 불필요) |
| 자원 | 서버 A 4코어·16GB(ian 기억, 미확인). VM 3대 예: cp 2vCPU/4GiB, worker 2vCPU/4GiB ×2 → 실제 사양은 12주 1일에 확인 |

## 6. 날짜별 계획 (로드맵 v4 §12주 요약)

| 날 | 할 일 | 끝 조건 |
|---|---|---|
| 1일 | 설치, provider 연결, pool·network 만 | pool·network apply |
| 2일 | base volume + VM 1대 (cloud-init: 사용자·키·고정 IP) | VM 1대 SSH |
| 3일 | `modules/libvirt_vm` 추출, `for_each` 로 worker 2대 | 3대 부팅, 이름·IP 고정 |
| 4일 | state 실습: `state list/show`, 드리프트, `import` 또는 `moved` | 드리프트를 plan 으로 설명 |
| 5일 | outputs → `local_file` 인벤토리, destroy → apply 재현, lock 파일 커밋, 작업 기록 | 다시 만들어도 같은 IP |

하지 않는 것: Terraform Cloud, Terragrunt, Packer, 0.7/0.8 예제 복사.

## 7. 명령어 치트시트 (envs/lab 안에서)

```bash
# 설치 (맥북)
brew tap hashicorp/tap && brew install hashicorp/tap/terraform
terraform version

# 시작
terraform init                    # provider 내려받기, .terraform.lock.hcl 생성
terraform init -upgrade           # 버전 제약 안에서 provider 올리기
terraform fmt -recursive          # 형식 맞추기 (커밋 전)
terraform validate                # 문법·참조 검사

# 계획과 적용
terraform plan                    # 미리 보기
terraform plan -out=tfplan        # 계획 저장 → 그대로 적용 (실무 권장)
terraform apply tfplan
terraform apply -target=module.worker   # 일부만 (비상용, 습관화 금지)
terraform destroy                 # 전부 지우기

# 상태 보기·고치기
terraform state list
terraform state show 'module.worker["k8s-w1"].libvirt_domain.this'
terraform state mv  <old> <new>   # 이름 변경 (코드에서는 moved 블록 권장)
terraform state rm  <addr>        # state 에서만 빼기 (실제 자원은 남음)
terraform import    <addr> <id>   # 있는 자원 들이기 (또는 import 블록)
terraform output -json            # 출력값 → 스크립트·Ansible 에서 사용
terraform plan -refresh-only      # 드리프트만 확인
terraform console                 # 식(expression) 실험

# 서버 A 에서 결과 확인
virsh -c qemu:///system list --all
virsh -c qemu:///system net-list --all
virsh -c qemu:///system pool-list --all
```

## 8. 실무 습관

1. plan 을 읽고 나서 apply. `-/+` 가 보이면 멈추고 이유를 찾는다.
2. 버전 고정: `required_version`, provider `version`, `.terraform.lock.hcl` 커밋.
3. state 는 git 에 넣지 않는다. `.gitignore`: `.terraform/`, `*.tfstate`, `*.tfstate.*`, `tfplan`.
4. 비밀값은 tfvars 에 넣지 않는다. 필요하면 환경변수 `TF_VAR_xxx` 와 `sensitive = true`.
5. 여러 개는 `for_each`(이름 키). `count` 는 중간 하나를 빼면 뒤 번호가 밀려 다시 만들어진다.
6. 손으로 바꾼 것(virsh 로 수정)은 다음 plan 에서 드리프트로 보인다. 고칠 때도 코드로.

## 9. 공식 문서 · 참고 자료

영문(공식, 1차 자료):

- Terraform 문서 홈: https://developer.hashicorp.com/terraform/docs
- 입문 튜토리얼: https://developer.hashicorp.com/terraform/tutorials
- 설치: https://developer.hashicorp.com/terraform/install
- CLI 명령: https://developer.hashicorp.com/terraform/cli/commands
- 언어(HCL) 문서: https://developer.hashicorp.com/terraform/language
- State: https://developer.hashicorp.com/terraform/language/state
- Modules: https://developer.hashicorp.com/terraform/language/modules
- `moved` 블록 / import 블록: https://developer.hashicorp.com/terraform/language/moved , https://developer.hashicorp.com/terraform/language/import
- pg backend (16주): https://developer.hashicorp.com/terraform/language/backend/pg
- libvirt provider (registry 문서): https://registry.terraform.io/providers/dmacvicar/libvirt/latest/docs
- libvirt provider 소스·릴리스 노트(0.9 마이그레이션 안내 포함): https://github.com/dmacvicar/terraform-provider-libvirt , https://github.com/dmacvicar/terraform-provider-libvirt/releases
- Terraform 릴리스: https://github.com/hashicorp/terraform/releases
- cloud-init 문서: https://cloudinit.readthedocs.io/

한국어:

- HashiCorp 한국어 블로그(Terraform): https://www.hashicorp.com/ko/blog/products/terraform
- Oracle "초보자를 위한 OCI Terraform" (개념 설명은 클라우드 무관): https://docs.oracle.com/ko/learn/oci-terraform-for-beginners
- Google Cloud 한국어 Terraform 개요: https://docs.cloud.google.com/compute/docs/terraform?hl=ko

HashiCorp 공식 문서(developer.hashicorp.com)는 한국어판이 없다. 용어는 영문 문서 기준으로 익힌다.  
버전 확인(2026-12-05): libvirt provider 최신 0.9.9(2026-08-30). Terraform CLI 는 1.17 계열이 최신 안정(GitHub 릴리스 페이지는 1.17.1, 릴리스 집계 사이트는 1.17.3 으로 표시가 달라 `~> 1.17` 로 적었다). 12주 1일에 `brew` 로 설치한 버전을 기준으로 고정한다.
