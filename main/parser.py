import logging
import re
from pathlib import Path
from typing import Iterator, List, Optional, TypedDict

logger = logging.getLogger(__name__)

# Nginx 기본 액세스 로그에서 추출할 필드
DEFAULT_LOG_PATTERN = (
    r'(?P<ip>\S+) - - \[(?P<time>[^\]]+)\] "(?P<method>\S+) (?P<path>\S+) [^"]+" (?P<status>\d+)'
)


class LogEntry(TypedDict):
    """파싱된 로그 한 줄의 구조."""

    ip: str
    time: str
    method: str
    path: str
    status: int


class LogParser:
    """Nginx 스타일 액세스 로그 파서."""

    def __init__(self, log_pattern: Optional[str] = None) -> None:
        # 패턴을 미리 컴파일해 반복 파싱 비용을 줄임
        self._pattern = re.compile(log_pattern or DEFAULT_LOG_PATTERN)

    def parse_line(self, line: str) -> LogEntry:
        """로그 한 줄을 파싱해 LogEntry로 반환. 실패 시 ValueError."""
        match = self._pattern.search(line)
        if not match:
            raise ValueError(f"Failed to parse log line: {line.strip()}")

        data = match.groupdict()
        return LogEntry(
            ip=data["ip"],
            time=data["time"],
            method=data["method"],
            path=data["path"],
            status=int(data["status"]),
        )

    def parse_lines(self, lines: Iterator[str]) -> List[LogEntry]:
        """줄 스트림을 파싱. 실패 줄은 경고 후 스킵."""
        parsed: List[LogEntry] = []
        for line_num, line in enumerate(lines, 1):
            if not line.strip():
                continue
            try:
                parsed.append(self.parse_line(line))
            except ValueError as e:
                logger.warning("Line %s skipped: %s", line_num, e)
        return parsed

    def parse_file(self, file_path: str | Path) -> List[LogEntry]:
        """파일을 읽어 파싱된 로그 리스트 반환. 없으면 FileNotFoundError."""
        path = Path(file_path)
        try:
            with path.open("r", encoding="utf-8") as f:
                return self.parse_lines(f)
        except FileNotFoundError:
            logger.error("File not found: %s", path)
            raise
