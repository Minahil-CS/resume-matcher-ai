import pytest
from fastapi.testclient import TestClient

from matcher.api.main import MatchRequest, app

BODY = MatchRequest.model_config["json_schema_extra"]["example"]


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


def test_health(client):
    assert client.get("/healthz").json() == {"status": "ok", "model_version": "hybrid-v1.0"}


def test_match_reports_missing_skill(client):
    response = client.post("/api/v1/match", json=BODY)
    assert response.status_code == 200
    data = response.json()
    assert data["missing_required"] == ["docker"]
    assert 0 <= data["score"] <= 100 and data["request_id"].startswith("req_")


@pytest.mark.parametrize("change", [
    {"candidate_years_exp": -1},
    {"required_skills": []},
    {"required_skills": ["python"] * 101},
    {"candidate_resume": "x" * 50_001},
    {"unknown_field": 1},
])
def test_invalid_input_is_422(client, change):
    assert client.post("/api/v1/match", json={**BODY, **change}).status_code == 422
