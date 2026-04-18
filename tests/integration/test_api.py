"""Integration tests for the FastAPI endpoints."""
import pytest
from httpx import AsyncClient, ASGITransport

from api.main import app


@pytest.fixture
async def client():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c


@pytest.mark.asyncio
async def test_health_check(client):
    response = await client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


@pytest.mark.asyncio
async def test_list_jobs_empty(client):
    response = await client.get("/api/v1/jobs")
    assert response.status_code == 200
    assert isinstance(response.json(), list)


@pytest.mark.asyncio
async def test_list_applications_empty(client):
    response = await client.get("/api/v1/applications")
    assert response.status_code == 200
    assert isinstance(response.json(), list)


@pytest.mark.asyncio
async def test_analytics_summary(client):
    response = await client.get("/api/v1/applications/analytics/summary")
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_resume_upload_invalid_type(client):
    response = await client.post(
        "/api/v1/resume/upload",
        files={"file": ("test.txt", b"some text content", "text/plain")},
    )
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_pipeline_start_valid(client):
    response = await client.post(
        "/api/v1/pipeline/start",
        json={
            "search_terms": ["Python Engineer"],
            "locations": ["Remote"],
            "min_match_score": 0.70,
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert "task_id" in data


@pytest.mark.asyncio
async def test_pipeline_start_invalid_score(client):
    response = await client.post(
        "/api/v1/pipeline/start",
        json={
            "search_terms": ["Python"],
            "min_match_score": 1.5,  # invalid
        },
    )
    assert response.status_code == 422
