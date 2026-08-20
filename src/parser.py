import logging
import re
from pathlib import Path
from typing import Iterator, List, Optional, TypedDict

logger = logging.getLogger(__name__)

#127.0.0.1 - frank [16/Aug/2026:14:15:30 +0900] "GET /index.html HTTP/1.1" 200 2326
#(IP) (identd 사용자 이름) (인증된 사용자 ID) [요청 시각] "(요청 라인)" (상태코드) (전송 바이트 수)

# (?P<이름>...) 구문은 "그룹에 이름을 붙여주는 기능"
# \s+ : 공백이 1개 이상 있는것을 의미
# \S+ : 공백이 나오기 전까지의 모든 문자열
# ^ : 문자열의 시작을 의미
# $ : 문자열의 끝을 의미
# [^\]]+ : ]가 아닌 문자 1개 이상


# Aapache common Log 파서
APACHE_COMMON_LOG_PATTERN = (r"""
    ^(?P<ip>\S+)\s+                     # 클라이언트 IP (\S+는 공백이 아닌 문자열)
    (?P<ident>\S+)\s+                   # identd 사용자 이름 (\S+는 공백이 아닌 문자열)
    (?P<user>\S+)\s+                    # 인증된 사용자 ID (\S+는 공백이 아닌 문자열)
    \[(?P<time>[^\]]+)\]\s+             # 요청 시각 ([^\]]+는 대괄호 안의 문자열)
    "(?P<method>\S+)\s+                 # # http method (GET, POST, PUT, DELETE, etc.)
    (?P<path>\S+)\s+                    # 요청 경로 (URL)
    (?P<protocol>[^"]+)"\s+            # http protocol (HTTP/1.1, HTTP/2.0, etc.) (따옴표 안의 문자열)
    (?P<status>\d+)\s+                  # 상태코드 (숫자)
    (?P<size>\d+|-)$                      # 전송 바이트 수 (숫자 혹은 -)
""")

class ApacheCommonLogEntry(TypedDict):
    """ 파싱된 로그 한 줄의 구조 """
    ip: str
    ident: str
    user: str
    time: str
    method: str
    path : str
    protocol: str
    status : int
    size : int | None
    
class LogParser:
    """ Apache common Log parser"""
    
    # __init__ : 인스턴스를 만들 때 자동으로 호출되는 생성자
    # self : 만들어진 객체 자신 (항상 첫번째 인자)
    # log_pattern : Optional[str] : log_pattern은 str이거나, None일 수 있다.
    # = None : 인자를 안넘기면 기본값은 None 
    # -> None : 이 함수는 값을 반환하지 않음
    def __init__(self, log_pattern: Optional[str] = None) -> None:
        # re 모듈의 compile 함수를 활용하여 log_pattern이 있으면 그걸 쓰고 없으면 APACHE_COMMON_LOG_PATTERN을 컴파일하여 저장
        # re.compile(pattern) : pattern을 컴파일하여 정규식 객체를 반환
        # self._pattern : 파서 객체 내부에 저장되는 패턴 객체 (외부에서 직접 쓰지 말고 내부용)
        self._pattern = re.compile(log_pattern or APACHE_COMMON_LOG_PATTERN, re.VERBOSE)
        
    def parse_line(self, line: str) -> ApacheCommonLogEntry:
        """ 로그 한 줄을 파싱해 ApacheCommonLogEntry로 반환. 실패 시 ValueError."""
        
        # compile된 패턴으로 line에서 매칭되는 부분을 찾아 match 객체로 반환
        # match : search 직후는 Match | None이고, if not match 통과 뒤에야 re.Match 객체
        match = self._pattern.search(line)
        if not match:
            raise ValueError(f"Failed to parse log line : {line.strip()}")
        
        # match.groupdict() : 매칭되는 부분보다 이름 있는 그룹((?P<이름>...))을 딕셔너리로 반환
        # data : 매칭되는 부분을 딕셔너리로 반환 (dict 타입)
        data = match.groupdict()
        
        return ApacheCommonLogEntry(
            ip=data["ip"],
            ident=data["ident"],
            user=data["user"],
            time=data["time"],
            method=data["method"],
            path=data["path"],
            protocol=data["protocol"],
            status=int(data["status"]), # 상태코드를 정수로 변환
            size=None if data["size"] == "-" else int(data["size"]) # 전송 바이트 수를 값이 "-"이면 None, 아니면 정수로 변환
        )
    # Iterator[str] : 문자열 이터레이터 (여러 줄의 문자열을 순회할 수 있는 객체) - index, str 타입
    def parse_lines(self, lines: Iterator[str]) -> List[ApacheCommonLogEntry]:
        """ 줄 스트림을 파싱. 실패 줄은 경고 후 스킵."""
        parsed: List[ApacheCommonLogEntry] = []
        
        # strip() : 문자열의 양쪽 공백을 제거
        # continue : 다음 반복으로 넘어감
        for line_num, line in enumerate(lines, 1):
            if not line.strip():
                continue
            try:
                parsed.append(self.parse_line(line))
            except ValueError as e:
                logger.warning("Line %s skipped: %s", line_num, e)
                
        return parsed
    
    # file_path: str | Path : 파일 경로 (문자열 혹은 Path 객체)
    def parse_file(self,file_path: str | Path) -> List[ApacheCommonLogEntry]:
        """ 파일을 읽어 파싱된 로그 리스트 반환. 없으면 FileNotFoundError."""
        path = Path(file_path)
        try:
            # path.open("r", encoding="utf-8") : 파일을 읽어오는 함수, 인코딩을 utf-8로 설정
            # f : 파일 객체
            with path.open("r", encoding="utf-8") as f:
                return self.parse_lines(f)
        except FileNotFoundError:
            logger.error("File not found: %s", path)
            raise
            