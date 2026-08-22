import pytest
from fastapi.testclient import TestClient
from log_db_to_api import app

# fastAPI의 TestClient 생성
client = TestClient(app)


# 루트/기본 API 테스트
def test_get_logs_status_code():
    response = client.get("api/v1/logs")
    # http 응답 코드가 200 ok 인지 검증
    assert response.status_code == 200
    
    data = response.json()
    # 응답 JSON에 "total"과 "logs" 키가 존재하는지 검증
    assert "total" in data
    assert "logs" in data
    assert isinstance(data["logs"], list)

# 쿼리 파라미터(limit) 동작 테스트
def test_get_logs_limit():
    limit_num = 2
    response = client.get(f"api/v1/logs?limit={limit_num}")
    assert response.status_code == 200
    
    data = response.json()
    # 요청한 limit 수만큼의 로그가 반환되는지 검증
    assert len(data["logs"]) == limit_num
    
# 상태 코드 필터링 테스트
def test_get_logs_with_status_filter():
    response = client.get("api/v1/logs?status_code=200")
    assert response.status_code == 200
    
    data = response.json()
    
    for log in data["logs"]:
        assert log["status"] == 200
        
        
# 통계 API 테스트
def test_get_log_stats():
    response = client.get("api/v1/logs/stats")
    assert response.status_code == 200
    assert "status_distribution" in response.json()
    
def test_get_log_stats_ip():
    response = client.get("api/v1/logs/stats-ip")
    assert response.status_code == 200
    assert "ip_distribution" in response.json()
    
    
  