# Ansible 입문 가이드 — log-analyzer 11주차 기준

대상: Ansible 을 처음 쓰는 엔지니어 (shell·SSH·Linux 는 익숙함)  
기준: ansible-core 2.22 (맥북), 대상 서버 A = Oracle Linux 8.9, 192.168.35.72:10022, 로드맵 v4(17주) 11·13주차  
읽는 법: 1장 그림으로 전체를 잡고, 2장 용어, 3장 실행 흐름, 4–5장에서 내 저장소의 `ansible/` 폴더와 연결한다. 6장 명령어는 옆에 두고 쓴다.  
함께 볼 문서: `docs/terraform/terraform_guide.md` (12주차, VM 만들기), `docs/20261205/ai_mlops_study_roadmap_17weeks.md` §11주

---

## 1. 한 장 요약

![전체 구조: 맥북(Control node)이 SSH 로 서버 A(Managed node)를 원하는 상태로 맞춘다](assets/ansible_big_picture.png)

- Ansible 은 **agentless** 다. 서버 A 에 데몬을 깔지 않는다. 맥북이 SSH 로 접속해 모듈(Python 코드)을 보내 실행하고 JSON 결과를 받는다. 그래서 서버 쪽에는 **SSH + Python** 만 있으면 된다.
- 셸 스크립트와 가장 큰 차이는 **선언형(declarative) + 멱등성(idempotency)** 이다. "docker-ce 를 설치해라" 가 아니라 "docker-ce 가 설치된 상태(`state: present`)여야 한다" 라고 적는다. 이미 그 상태면 아무것도 하지 않는다(`ok`). 그래서 몇 번을 돌려도 결과가 같다.
- Terraform 과의 구분: **Terraform = 무엇이 존재하는가(provisioning, VM·네트워크 생성)**, **Ansible = 그 안이 어떻게 설정되는가(configuration, 패키지·파일·서비스)**. 이 프로젝트는 11주 Ansible(서버 A) → 12주 Terraform(VM 3대) → 13주 Ansible(kubeadm) 순서로 둘을 잇는다.

## 2. 핵심 용어

| 용어 (English) | 뜻 | 이 프로젝트에서 |
|---|---|---|
| Control node | Ansible 을 실행하는 곳 | 맥북 (`brew` 의 ansible-core 2.22) |
| Managed node | 설정 대상 서버 | 서버 A `home-ol8.9` |
| Inventory | 대상 호스트와 그룹 목록 | `inventories/lab/hosts.ini` 의 `[kvm_hosts]` |
| Module | 한 가지 일을 하는 단위 코드 | `ansible.builtin.dnf`, `systemd_service`, `copy`, `get_url`, `user` |
| Task | 모듈 한 번 호출 + 이름 | `- name: Install Docker packages` |
| Play | "어느 호스트에 어떤 태스크/역할을" 묶음 | `site.yml` 의 `hosts: kvm_hosts` 블록 |
| Playbook | Play 들을 담은 YAML 파일 | `site.yml` |
| Role | 태스크·변수·핸들러·템플릿을 폴더 규칙으로 묶은 재사용 단위 | `roles/common`, `roles/docker` |
| Handler | 변경(changed)이 있을 때만 플레이 끝에 한 번 도는 태스크 | `Restart docker` (daemon.json 이 바뀔 때) |
| Facts | 실행 초반 setup 모듈이 모은 서버 정보 | `ansible_facts.distribution` = OracleLinux |
| Variables / precedence | 변수와 우선순위 (아래 3장) | `defaults/main.yml` < `group_vars` |
| become | sudo 로 권한 올리기 | `site.yml` 의 `become: true`, 사용자 `ansible` 은 NOPASSWD |
| Idempotency | 여러 번 실행해도 결과가 같음 | 2일차 두 번째 실행 `changed=0` |
| Check mode / diff | 바꾸지 않고 미리 보기 / 차이 표시 | `--check --diff` |
| Collection | 모듈·플러그인 배포 단위 (FQCN 의 앞부분) | `community.general.timezone`, `requirements.yml` |
| FQCN | Fully Qualified Collection Name, 모듈 전체 이름 | `ansible.builtin.dnf` 처럼 항상 전체 이름 (lint 권장) |
| Template (Jinja2) | 변수가 들어간 파일 | 4일차 `.env.j2` |
| Vault | 비밀값 암호화 | 4일차 `group_vars/kvm_hosts/vault.yml` |
| Tags | 일부 태스크/역할만 실행 | `--tags docker` |
| ansible-lint | 스타일·실수 검사기 | 5일차 경고 0 목표 |

## 3. 실행 흐름: ansible-playbook 한 번에 일어나는 일

![ansible-playbook 실행 순서와 ok/changed 판단](assets/ansible_run_flow.png)

변수 우선순위(variable precedence)는 실무에서 가장 많이 헷갈리는 부분이다. 22단계가 있지만 이 프로젝트에서 쓰는 것만 외우면 된다. 오른쪽이 이긴다.

```
role defaults/main.yml  <  inventory group_vars/all  <  group_vars/<그룹>  <  host_vars/<호스트>
  <  play vars  <  role vars/main.yml  <  set_fact / register  <  -e (extra vars, 항상 최우선)
```

- 역할의 "바꿔도 되는 기본값" 은 `defaults/` 에, 환경마다 다른 값은 `group_vars/` 에 둔다. `vars/` 는 거의 바꾸지 않는 상수용.
- 그래서 `roles/docker/defaults/main.yml` 의 `docker_users: [ansible]` 은 `group_vars/kvm_hosts/vars.yml` 에서 덮어쓸 수 있다.

## 4. 이 저장소의 ansible/ 폴더

```
ansible/
  ansible.cfg                     # ansible/ 안에서 실행하면 자동으로 읽힘
  requirements.yml                # 컬렉션 목록 → ansible-galaxy collection install -r
  site.yml                        # 진입 플레이북: kvm_hosts 에 common → docker (→ kvm_host …)
  inventories/lab/
    hosts.ini                     # [kvm_hosts] home-ol8.9 ansible_host=192.168.35.72 ansible_port=10022
    group_vars/all.yml            # ansible_python_interpreter: /usr/bin/python3.11
    group_vars/kvm_hosts/vars.yml # 그룹 변수 (평문)
    group_vars/kvm_hosts/vault.yml# 4일차: ansible-vault 로 암호화
  roles/
    common/   defaults/ tasks/ handlers/     # 2일차 완료
    docker/   defaults/ tasks/ handlers/     # 2일차 완료
    kvm_host/                                # 3일차: libvirt, /home/libvirt/images 풀
    log_analyzer/                            # 4일차: 코드 배포, .env 템플릿, compose up
    gh_runner/                               # 5일차: self-hosted runner 설치
```

역할 하나의 표준 폴더(role skeleton, `ansible-galaxy role init` 이 만드는 것):

| 폴더 | 들어가는 것 | 자동으로 읽히나 |
|---|---|---|
| `tasks/main.yml` | 태스크 목록 | 예 |
| `handlers/main.yml` | notify 로 부르는 핸들러 | 예 |
| `defaults/main.yml` | 기본 변수 (우선순위 가장 낮음) | 예 |
| `vars/main.yml` | 상수 변수 (높음) | 예 |
| `templates/` | `*.j2` (template 모듈의 src) | src 경로 기준 |
| `files/` | 그대로 복사할 파일 (copy 모듈의 src) | src 경로 기준 |
| `meta/main.yml` | 의존 역할, 지원 플랫폼 | 예 |

### 태스크 한 개 읽는 법 (roles/docker/tasks/main.yml 에서)

```yaml
- name: Deploy Docker daemon.json       # 사람이 읽는 이름. 결과 화면에 그대로 나옴
  ansible.builtin.copy:                 # 모듈 (FQCN)
    dest: /etc/docker/daemon.json       # ── 여기부터 모듈 인자 (한 칸 더 들여씀)
    mode: '0644'
    content: |
      { "log-driver": "json-file", "log-opts": { "max-size": "10m" } }
  notify:                               # ── 태스크 키워드 (모듈 이름과 같은 칸)
    - Restart docker                    # 파일이 바뀌었을 때만 handler 실행
  # when:, register:, changed_when:, loop:, tags:, become: 도 모두 이 칸
```

2일차에 만난 `when` 오류가 바로 이 들여쓰기 문제였다. **모듈 인자는 모듈 아래, 태스크 키워드(`when`, `notify`, `register`, `loop`)는 모듈 이름과 같은 칸**.

## 5. 서버 A(OL8.9)에서 알아 둘 것

| 상황 | 내용 | 대응 |
|---|---|---|
| 시스템 Python 3.6 | ansible-core 2.22 의 대상 Python 최소 버전보다 낮음 | `ansible_python_interpreter: /usr/bin/python3.11` (시스템 3.6 은 그대로) |
| firewalld·SELinux 바인딩 | `python3-firewall`, `python3-libselinux` 등은 3.6 용 RPM | 3.11 에서 import 불가. firewalld 는 쓰지 않기로 결정(닫힌 개발망), SELinux 는 Disabled 유지 |
| SSH 포트 10022 | 기본 22 가 아님 | inventory 의 `ansible_port=10022` (또는 `~/.ssh/config`) |
| podman 기본 설치 | Docker 와 충돌 | docker 역할에서 podman·buildah·runc·containers-common 제거 |
| Docker 저장소 | centos 저장소는 26.x 에서 멈춤 | `download.docker.com/linux/rhel/docker-ce.repo` (29.x) |
| `--check` 한계 | `get_url`·`command` 는 check 모드에서 실제로 하지 않음 → 뒤 태스크가 실패할 수 있음 | 미리 보기 결과로 받아들이거나, 해당 태스크에 `check_mode: false` (조회만 하는 경우) |
| `command`/`shell` | 항상 changed 로 보고 | 조회용은 `changed_when: false`, 가능하면 전용 모듈 사용 |

## 6. 명령어 치트시트 (ansible/ 안에서)

```bash
# 설치·확인
brew install ansible                       # ansible-core 포함
ansible --version                          # config file = .../ansible/ansible.cfg 줄 확인
ansible-galaxy collection install -r requirements.yml

# 인벤토리
ansible-inventory --graph                  # 그룹·호스트 트리
ansible-inventory --host home-ol8.9        # 그 호스트에 붙는 변수

# ad-hoc (플레이북 없이 모듈 한 번)
ansible all -m ping                        # SSH + Python 확인 (ICMP ping 아님)
ansible kvm_hosts -m setup -a 'filter=ansible_distribution*'
ansible kvm_hosts -b -m dnf -a 'name=htop state=present'   # -b = become

# 플레이북
ansible-playbook site.yml --syntax-check
ansible-playbook site.yml --list-tasks
ansible-playbook site.yml --check --diff   # 미리 보기
ansible-playbook site.yml                  # 적용
ansible-playbook site.yml --tags docker    # 한 역할만
ansible-playbook site.yml --start-at-task "Install Docker packages"
ansible-playbook site.yml -v / -vvv        # 자세히 (-vvv 는 SSH 까지)

# 비밀값 (4일차)
ansible-vault create inventories/lab/group_vars/kvm_hosts/vault.yml
ansible-vault edit   inventories/lab/group_vars/kvm_hosts/vault.yml
ansible-playbook site.yml --ask-vault-pass

# 검사 (5일차)
ansible-lint                               # 저장소 규칙 위반 표시
ansible-doc ansible.builtin.dnf            # 모듈 인자 설명 (오프라인)
```

## 7. 실무 습관 (리뷰에서 보는 것)

1. **모듈 우선, `shell`/`command` 는 마지막 수단.** 쓸 때는 `creates:`/`removes:` 또는 `changed_when` 으로 멱등하게.
2. **FQCN** (`ansible.builtin.copy`) 과 태스크마다 `name:`.
3. 바뀔 수 있는 값은 `defaults/` 변수로 빼고, 비밀값은 Vault + 그 태스크에 `no_log: true`.
4. 재시작은 handler 로. 태스크에서 직접 `state: restarted` 하면 매번 재시작되어 멱등이 깨진다.
5. 적용 전 `--check --diff`, 적용 후 한 번 더 실행해 **`changed=0`** 확인.
6. `ansible-lint` 경고 0. YAML 은 `---` 로 시작, 파일 끝 줄바꿈, 줄 끝 공백 없음, `key:`(콜론 앞 공백 없음).

## 8. 로드맵에서의 위치

| 주차 | Ansible 이 하는 일 |
|---|---|
| 11주 | 서버 A 구성: `common`·`docker`(완료) → `kvm_host` → `log_analyzer`(Vault) → `gh_runner`, lint |
| 12주 | (Terraform 이 VM 3대를 만들고 `outputs.tf` 로 13주용 인벤토리 파일 생성) |
| 13주 | 그 인벤토리로 `k8s_common`·`k8s_control`·`k8s_worker` 역할 → kubeadm 1.37 클러스터 |
| 16주 | 운영 심화(백업·패치)에서 같은 플레이북 재사용 |

하지 않는 것: AWX/AAP, kubespray, 동적 인벤토리 플러그인, 직접 만든 모듈.

## 9. 공식 문서 · 참고 자료

영문(공식, 1차 자료):

- Ansible Core 문서 홈: https://docs.ansible.com/projects/ansible-core/
- Getting started / Playbook 기초: https://docs.ansible.com/projects/ansible/latest/getting_started/index.html
- 변수 사용법(Using variables, 우선순위 표 포함): https://docs.ansible.com/projects/ansible/latest/playbook_guide/playbooks_variables.html
- 우선순위 규칙 전체(설정·옵션·변수): https://docs.ansible.com/projects/ansible/latest/reference_appendices/general_precedence.html
- Roles: https://docs.ansible.com/projects/ansible/latest/playbook_guide/playbooks_reuse_roles.html
- Check mode / diff: https://docs.ansible.com/projects/ansible/latest/playbook_guide/playbooks_checkmode.html
- Vault: https://docs.ansible.com/projects/ansible/latest/vault_guide/index.html
- ansible-core 2.22 Porting Guide: https://docs.ansible.com/projects/ansible-core/devel/porting_guides/porting_guide_core_2.22.html
- 릴리스·지원 Python 표: https://docs.ansible.com/projects/ansible/latest/reference_appendices/release_and_maintenance.html
- ansible-lint: https://ansible.readthedocs.io/projects/lint/
- 모듈 문서: `ansible.builtin` https://docs.ansible.com/projects/ansible/latest/collections/ansible/builtin/index.html

한국어:

- Red Hat: Ansible 핵심 개념과 자동화 학습하기 https://www.redhat.com/ko/topics/automation/learning-ansible-tutorial
- Red Hat Ansible Automation Platform 2.5 한국어 문서 https://docs.redhat.com/ko/documentation/red_hat_ansible_automation_platform/2.5 (AAP 제품 문서지만 플레이북 기초 장은 core 와 같다)
- Red Hat 한국어 eBook "Ansible 소개" https://www.redhat.com/rhdc/managed-files/ma-intro-to-ansible-ebook-f31032-202204-ko.pdf

공식 커뮤니티 문서(docs.ansible.com)는 한국어판이 없다. 용어는 영문 문서 기준으로 익히고, 한국어 자료는 개념 잡기용으로 본다. 링크는 2026-12-05 에 확인했다(docs.ansible.com 은 `/projects/...` 경로로 바뀌었고 예전 경로는 넘겨준다).
