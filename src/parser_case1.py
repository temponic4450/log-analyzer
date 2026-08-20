import re
import logging
from typing import Optional, Dict, Any

# logging.basicConfig : 이 파일을 직접 실행할 때 로그가 콘솔에 보이게 설정
# level=INFO : INFO 이상만 출력 (DEBUG는 숨김)
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")

# Apache Combined Log Format
# Common Log 뒤에 referer, user_agent가 더 붙는 형태
# 127.0.0.1 - frank [16/Aug/2026:14:15:30 +0900] "GET /index.html HTTP/1.1" 200 2326 "http://example.com" "Mozilla/5.0"
# (IP) (ident) (user) [시각] "(요청 라인)" (상태코드) (바이트) "(referer)" "(user-agent)"
#
# (?P<이름>...) : 그룹에 이름을 붙임 → match.groupdict()로 꺼냄
# \S+ : 공백이 아닌 문자 1개 이상
# [^\]]+ : ]가 아닌 문자 1개 이상 (대괄호 안 시각)
# \d{3} : 숫자 정확히 3자리 (상태코드)
# (?:\s+"..."\s+"...")? : Combined 전용 뒤쪽 2필드. ?라서 없어도 Common Log도 매칭됨
APACHE_COMBINED_PATTERN = re.compile(
    r'^(?P<ip>\S+)\s+(?P<ident>\S+)\s+(?P<user>\S+)\s+\['
    r'(?P<time>[^\]]+)\]\s+"(?P<method>\S+)\s+(?P<path>\S+)\s+'
    r'(?P<protocol>[^"]+)"\s+(?P<status>\d{3})\s+(?P<bytes>\d+|-)'
    r'(?:\s+"(?P<referer>[^"]*)"\s+"(?P<user_agent>[^"]*)")?'
)

# Optional[Dict[str, Any]] : 성공하면 dict, 빈 줄이면 None
def parse_apache_access_log(line: str) -> Optional[Dict[str, Any]]:
    """Apache Access Log 한 줄을 파싱하여 dict 반환, 정규식 불일치나 형 변환 실패 시 Exception 발생"""
    line = line.strip()  # 양쪽 공백/개행 제거
    if not line:
        return None  # 빈 줄은 에러가 아니라 "건너뛸 대상"

    # match : 문자열 시작(^)부터 패턴이 맞는지 검사. 안 맞으면 None
    match = APACHE_COMBINED_PATTERN.match(line)

    if not match:
        raise ValueError("Apache Combined 정규식 패턴 미매핑(포맷 손상)")

    # groupdict() : 이름 있는 그룹을 {"ip": "...", "status": "..."} 형태로 반환
    data = match.groupdict()

    # 데이터 정제 및 타입 변환 (Fail - safe)
    # 문자열로 잡힌 status/bytes를 숫자로 바꿈. 실패하면 이 줄 전체를 실패로 취급
    try:
        status_code = int(data["status"])
        # Apache 로그에서 bytes가 없는 경우 '-' 로 표기 → 여기선 0으로 치환
        bytes_send = 0 if data["bytes"] == "-" else int(data["bytes"])
    except ValueError as e:
        raise ValueError(f"숫자 형 변환 에러 (status or bytes): {e}")

    # Combined 뒤 필드가 없으면 referer/user_agent 그룹 값은 None
    # 값이 "-" 이면 "없음"이므로 None으로 통일
    return {
        "client_ip": data["ip"],
        "user_id" : None if data["user"] == "-" else data["user"],
        "timestamp" : data["time"],
        "method" : data["method"],
        "path": data["path"],
        "protocol": data["protocol"],
        "status_code": status_code,
        "bytes_sent": bytes_send,
        "referer": None if data["referer"] == "-" else data["referer"],
        "user_agent": None if data["user_agent"] == "-" else data["user_agent"],
    }

# dlq_file : Dead Letter Queue. 파싱 실패한 원본 줄을 따로 모아 두는 파일
def run_apache_etl_pipeline(input_file: str, dlq_file:str = "parsing_errors.log"):
    """ Apache 로그 파일에서 정상 데이터 추출 및 파싱 실패 데이터 DLQ 격리"""
    valid_records = []  # 성공한 dict들을 담는 리스트
    failed_count = 0

    # with 두 파일을 한 번에 염. 블록이 끝나면 둘 다 자동 close
    # errors="replace" : 디코딩 안 되는 바이트가 있어도 중단하지 않고 대체 문자로 읽음
    # "a" : append. 기존 DLQ를 덮어쓰지 않고 뒤에 이어 씀
    with open(input_file, "r", encoding="utf-8", errors="replace") as infile, open(dlq_file, "a", encoding="utf-8") as dlqfile:

        # enumerate(..., 1) : 줄 번호를 1부터 매김 (에러 로그에 위치 표시용)
        for line_num, line in enumerate(infile, 1):
            if not line.strip():
                continue  # 빈 줄은 성공/실패 카운트에 넣지 않음

            try:
                record = parse_apache_access_log(line)
                if record:
                    valid_records.append(record)
            except Exception as err:
                # 한 줄 실패가 전체 파이프라인을 멈추지 않게 여기서 잡음
                failed_count += 1

                # DLQ 파일에 실패 원인, 줄 번호, 원본 로그 남기기
                dlqfile.write(f"[Line {line_num}] Reason : {err} | Raw : {line.strip()}\n")

    logging.info(f"파싱 완료 - 성공 : {len(valid_records)}건 / DLQ 격리(실패): {failed_count}건")

    return valid_records
