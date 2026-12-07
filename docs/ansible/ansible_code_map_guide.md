# Ansible 코드 지도 — ansible/ 폴더에서 길 찾기 (11주차 4일차 기준)

대상: Ansible 용어는 봤는데, 막상 태스크를 쓰려면 "이 값은 어디에 두지? 이 이름은 어디서 오지?" 가 막히는 사람  
기준: 저장소 `ansible/` (common, docker, kvm_host, log_analyzer 역할), ansible-core 2.22, 서버 A home-ol8.9  
함께 볼 문서: `docs/ansible/ansible_guide.md` (용어·실행 흐름), `ansible/roles/log_analyzer/` 의 "수정 이유" 주석

---

## 1. 한 장 요약: 질문 → 파일

Ansible 은 **폴더 이름과 파일 이름이 약속**이다. 내가 import 하지 않아도 정해진 자리에 두면 Ansible 이 알아서 읽는다. 그래서 길 찾기는 "이 질문의 답은 어느 자리에 있나" 를 외우는 것이다.

| 내가 묻는 것 | 답이 있는 파일 | 4일차 예 |
|---|---|---|
| 어느 서버에? 접속 주소는? | `inventories/lab/hosts.ini` | `home-ol8.9 ansible_host=192.168.35.72` |
| 접속 계정·키·인벤토리 위치는? | `ansible.cfg` | `remote_user = ansible`, `vault_password_file` |
| 모든 서버 공통 값은? | `inventories/lab/group_vars/all.yml` | `ansible_python_interpreter` |
| 이 그룹(서버 A)만의 값은? | `group_vars/kvm_hosts/vars.yml` | `kvm_users`, `github_token` |
| 비밀값은? | `group_vars/kvm_hosts/vault.yml` (암호화) | `vault_github_token` |
| 어떤 역할을 어떤 순서로? | `site.yml` | `roles: common → docker → kvm_host → log_analyzer` |
| 역할이 할 일(순서)은? | `roles/<역할>/tasks/main.yml` | git → .env → compose up |
| 역할의 기본값은? | `roles/<역할>/defaults/main.yml` | `log_analyzer_app_dir: /opt/log-analyzer` |
| 서버에 놓을 "변수가 들어간 파일"은? | `roles/<역할>/templates/*.j2` | `env.j2` → 서버의 `docker/.env` |
| 바뀌었을 때만 할 일(재시작)은? | `roles/<역할>/handlers/main.yml` | `Restart log_analyzer web-api` |
| 모듈 사용법은? | `ansible-doc <모듈 FQCN>` | `ansible-doc community.docker.docker_compose_v2` |

## 2. 실행할 때 Ansible 이 파일을 읽는 순서

![ansible-playbook site.yml 이 읽는 파일과 연결](assets/ansible_file_map.png)

1. `ansible/` 안에서 실행하면 **`ansible.cfg`** 가 자동으로 읽힌다. 여기서 인벤토리 경로, roles 폴더, 접속 계정, 볼트 비밀번호 파일 위치를 안다.
2. **인벤토리**(`hosts.ini`)에서 호스트와 그룹을 정한다. 그리고 인벤토리 옆의 `group_vars/<그룹 이름>/` 안의 **모든 yml** 을 그 그룹 변수로 읽는다. 파일 이름(vars.yml, vault.yml)은 자유이고, 폴더 이름이 그룹 이름과 같아야 한다. 암호화된 파일은 볼트 비밀번호로 풀어서 읽는다.
3. **`site.yml`** 의 `hosts: kvm_hosts` 가 2의 그룹을 고른다. `roles:` 에 쓴 이름으로 `roles/<이름>/` 폴더를 찾는다 (ansible.cfg 의 `roles_path = roles`).
4. 역할 폴더에서 **`defaults/main.yml`** 을 변수로 올리고, **`tasks/main.yml`** 을 위에서 아래로 실행한다. `main.yml` 이라는 이름이 약속이라 import 문이 없다.
5. 태스크 안의 `template: src: env.j2` 는 경로를 안 써도 **같은 역할의 `templates/`** 에서 찾는다. (`copy: src:` 는 `files/` 에서 찾는다)
6. 태스크가 changed 이고 `notify: <이름>` 이 있으면, 플레이 끝에 **`handlers/main.yml` 에서 name 이 글자까지 같은** handler 를 한 번 실행한다.

### 폴더 약속 정리 (roles/<역할>/ 아래)

| 폴더 | 자동으로 읽히나 | 무엇을 두나 | 틀리기 쉬운 점 |
|---|---|---|---|
| `defaults/main.yml` | 예 | 바꿔도 되는 기본값. `이름: 값` 딕셔너리 | `- name:` 리스트로 쓰면 변수가 아니다 |
| `vars/main.yml` | 예 | 거의 안 바꾸는 상수 (우선순위 높음) | 기본값을 여기 두면 group_vars 로 못 덮는다 |
| `tasks/main.yml` | 예 | `- name:` 태스크 리스트 | `no_log`, `notify`, `become` 은 태스크 키워드 |
| `handlers/main.yml` | 예 | notify 로 부를 태스크 | notify 문자열과 name 이 다르면 "handler 없음" 에러 |
| `templates/` | src 로 찾음 | Jinja2 파일 `*.j2` | 결과 파일의 owner/mode 는 태스크 옵션 |
| `files/` | src 로 찾음 | 그대로 복사할 파일 | 변수가 들어가면 templates 로 |
| `meta/main.yml` | 예 | 의존 역할, galaxy 정보 | 이번 주는 안 씀 |

## 3. 변수 한 개를 끝까지 따라가기

![비밀값과 평문 값이 서버 A 까지 가는 길](assets/ansible_var_trace.png)

### 비밀값: github_token

1. `vault.yml` (암호화): `vault_github_token: github_pat_…` — 실제 값은 여기 한 곳에만 있다.
2. `vars.yml` (평문): `github_token: "{{ vault_github_token }}"` — 이름만 연결한다. `grep -rn github_token` 으로 쓰임새를 찾을 때 암호화 파일을 열 필요가 없다.
3. `tasks/main.yml` 3번: `repo: "https://{{ github_token }}@{{ log_analyzer_git_repo }}"` + `no_log: true`. 실패 메시지와 `-v` 출력에 repo 주소가 찍히므로 가린다.

평문 파일(vars.yml, defaults)에 토큰을 직접 쓰면 커밋 한 번으로 GitHub 에 올라간다. 리뷰 기준은 **`git diff` 에 비밀값 평문이 한 글자도 없어야 한다** 이다.

### 평문 값: Kafka 가 알려 줄 주소

1. `hosts.ini`: `ansible_host=192.168.35.72` — 인벤토리 변수.
2. `defaults`: `log_analyzer_kafka_broker_address: "{{ ansible_host }}"` — IP 를 두 번 쓰지 않는다.
3. `templates/env.j2`: `KAFKA_ADVERTISED_HOST={{ log_analyzer_kafka_broker_address }}`
4. 서버 A `/opt/log-analyzer/docker/.env`: `KAFKA_ADVERTISED_HOST=192.168.35.72`
5. `docker-compose.yml`: `PLAINTEXT_HOST://${KAFKA_ADVERTISED_HOST:-localhost}:9092` — `.env` 가 없는 맥북은 `:-` 뒤의 localhost.

`{{ }}` 는 **Ansible(Jinja2)** 이 맥북에서 채우고, `${ }` 는 **Docker Compose** 가 서버에서 채운다. 두 문법이 섞여 보이면 "누가 언제 채우나" 로 구분한다.

### 변수가 어디서 왔는지 확인하는 명령 (ansible/ 안에서)

```
grep -rn log_analyzer_kafka_broker_address .          # 정의와 쓰임새 전부
ansible-inventory --host home-ol8.9 --yaml            # 인벤토리·group_vars 가 준 값 (볼트 포함)
ansible kvm_hosts -m debug -a "var=github_token"      # 최종 값 (비밀은 화면에 나오니 주의)
ansible-playbook site.yml --tags log_analyzer --check --diff   # 바뀔 내용 미리 보기
```

## 4. 우선순위: 같은 이름이 두 곳에 있으면

오른쪽이 이긴다. 이 저장소에서 쓰는 것만 적었다.

```
role defaults  <  group_vars/all  <  group_vars/kvm_hosts  <  host_vars  <  role vars  <  register/set_fact  <  -e
```

- 역할의 기본값은 `defaults/` 에 두고, 서버 A 만 다른 값은 `group_vars/kvm_hosts/vars.yml` 에서 같은 이름으로 덮는다. 3일차 `kvm_users` 가 이 실습이었다.
- 이름 충돌을 막으려고 역할 변수에는 역할 이름 접두사를 붙인다 (`log_analyzer_…`). 5일차 ansible-lint 의 `var-naming[no-role-prefix]` 규칙이 이것을 검사한다.
- 변수 이름은 대소문자를 구분한다. `Compose_project_path` 와 `compose_project_path` 는 다른 변수다.

## 5. 새 역할을 쓰는 순서 (빈 파일 앞에서 막힐 때)

1. **끝 조건부터** 적는다. 4일차: 맥북에서 8000/5001/9092 접속 + 두 번째 실행 changed=0.
2. `tasks/main.yml` 에 **사람 말로 단계만** 주석으로 쓴다. "git 설치 → 폴더 → 코드 → .env → compose up → 확인".
3. 단계마다 **모듈을 찾는다.** `ansible-doc -l | grep -i compose` 로 이름을 찾고, `ansible-doc <모듈>` 은 **EXAMPLES 부터** 읽는다. 그다음 Requirements, 그리고 쓸 옵션의 choices 를 본다 (`state: present/restarted/...`).
4. 예제를 붙여 넣고, **값은 전부 변수로 뺀다.** 경로·버전·포트는 `defaults/main.yml` 로 (접두사 붙여서).
5. 값 중 **비밀이 있으면** vault.yml 에 `vault_` 이름으로 넣고 vars.yml 에서 연결한다. 그 값을 쓰는 태스크에는 `no_log: true`.
6. 서버에 **파일을 만들어야 하면** 내용이 고정이면 `files/` + copy, 변수가 들어가면 `templates/*.j2` + template.
7. **바뀌었을 때만 할 일**(재시작)은 handlers 로 빼고 태스크에 `notify`. 이름은 복사해서 붙인다.
8. `site.yml` 의 `roles:` 에 태그와 함께 등록한다.
9. `--check --diff` 로 미리 보고, 실제 실행, **한 번 더 실행해서 changed=0** 확인. changed 가 남는 태스크가 있으면 그 태스크가 "매번 무언가 바꾸는" 이유를 찾는다 (command 의 changed_when, build: always, 1회용 컨테이너 재시작 등).

## 6. 4일차 리뷰에서 나온 실수와 원인

| 증상 | 원인 | 고친 방법 |
|---|---|---|
| defaults 값이 안 읽힘 | `- name:` 리스트(태스크 모양)로 씀 | `이름: 값` 딕셔너리로 |
| `Compose_project_path` is undefined | 대소문자 다름 | 소문자 + 접두사로 통일, grep 으로 확인 |
| 토큰·비밀번호가 vars.yml 평문 | 볼트 연결 구조를 거꾸로 이해 | 값은 vault.yml, vars.yml 은 `{{ vault_… }}` 만 |
| `vault-password-file:` 을 변수로 씀 | 설정과 변수 구분 | ansible.cfg `[defaults] vault_password_file` |
| `docker_compose` 모듈 없음 | v1 모듈은 컬렉션 4.0 에서 삭제 | `docker_compose_v2` |
| `state: prevent` | 없는 값 | ansible-doc 의 choices 확인 |
| `.env` 에 `{# #}` 가 안 나옴 | Jinja 주석은 출력 안 됨 | `# {{ ansible_managed }}` |
| `owner=ansible` 이 .env 내용에 | 파일 속성과 파일 내용 혼동 | template 태스크의 `owner:` |
| 맥북 Kafka 가 서버 A 를 가리킴 | compose 에 IP 하드코딩 | `${KAFKA_ADVERTISED_HOST:-localhost}` + .env |
| 매번 changed=1 (예상) | 1회용 kafka-init 를 compose up 이 매번 재시작 | services 에서 빼고 토픽은 command + changed_when |

## 7. 4일차 실행 전 체크리스트

```
# 맥북, ansible/ 안에서
ls -l ~/.ansible/vault_pass_lab                 # 있고 -rw------- 인지 (vault.yml 만들 때 쓴 비밀번호)
ansible-vault view inventories/lab/group_vars/kvm_hosts/vault.yml   # vault_github_token 만 있는지
git diff | grep -i "github_pat\|password"       # 아무것도 안 나와야 함
ansible-galaxy collection install -r requirements.yml   # community.docker 가 있어야 docker_compose_v2
ansible-playbook site.yml --tags log_analyzer --check --diff
ansible-playbook site.yml --tags log_analyzer   # 첫 실행: 이미지 빌드로 몇 분
ansible-playbook site.yml --tags log_analyzer   # 두 번째: changed=0
curl -s -o /dev/null -w '%{http_code}\n' http://192.168.35.72:8000/docs   # 200
curl -s http://192.168.35.72:5001/health        # OK
nc -vz 192.168.35.72 9092                        # succeeded
```
