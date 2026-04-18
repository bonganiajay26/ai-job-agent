"""Unit tests for the Job Matching Agent."""
import pytest
from unittest.mock import patch
import numpy as np

from agents.job_matching.agent import JobMatchingAgent


@pytest.fixture
def agent():
    return JobMatchingAgent()


@pytest.fixture
def sample_profile():
    return {
        "name": "Jane Doe",
        "summary": "Senior Python developer with 8 years of backend engineering experience",
        "skills": ["Python", "FastAPI", "PostgreSQL", "Docker", "Kubernetes", "Redis", "AWS"],
        "experience": [
            {
                "title": "Senior Software Engineer",
                "company": "TechCorp",
                "bullets": [
                    "Built REST APIs serving 10M requests/day with FastAPI and PostgreSQL",
                    "Led migration to microservices architecture on Kubernetes",
                ],
            }
        ],
        "projects": [],
    }


@pytest.fixture
def sample_jobs():
    return [
        {
            "job_id": "j1",
            "title": "Senior Python Backend Engineer",
            "company": "StartupXYZ",
            "description": "Python, FastAPI, PostgreSQL, Docker, REST APIs, microservices, cloud infrastructure",
            "skills_required": ["Python", "FastAPI", "PostgreSQL", "Docker"],
            "platform": "remoteok",
            "url": "https://example.com/job/1",
            "remote": True,
        },
        {
            "job_id": "j2",
            "title": "React Frontend Developer",
            "company": "AnotherCo",
            "description": "React, TypeScript, CSS, Figma, UI/UX design",
            "skills_required": ["React", "TypeScript", "CSS"],
            "platform": "indeed",
            "url": "https://example.com/job/2",
            "remote": False,
        },
    ]


@pytest.mark.asyncio
async def test_matching_returns_high_score_for_relevant_job(agent, sample_profile, sample_jobs):
    with patch("agents.job_matching.agent.embed_batch") as mock_batch, \
         patch("agents.job_matching.agent.embed_text") as mock_text, \
         patch("agents.job_matching.agent.cosine_similarity") as mock_cos:
        # Python backend job → high similarity
        mock_batch.return_value = np.array([[0.9, 0.1], [0.1, 0.9]], dtype="float32")
        mock_text.return_value = np.array([0.9, 0.1], dtype="float32")
        mock_cos.return_value = 0.85

        results = await agent.run(sample_profile, sample_jobs, min_score=0.70)

    # Should pass the threshold
    assert len(results) >= 1
    assert all(r["match_score"] >= 0.70 for r in results)


@pytest.mark.asyncio
async def test_matching_filters_low_score_jobs(agent, sample_profile):
    irrelevant_jobs = [
        {
            "job_id": "j99",
            "title": "Chef de Cuisine",
            "company": "Restaurant",
            "description": "Cooking, kitchen management, Michelin star experience",
            "skills_required": ["Cooking", "Kitchen management"],
            "platform": "indeed",
            "url": "https://example.com/job/99",
            "remote": False,
        }
    ]

    with patch("agents.job_matching.agent.embed_batch") as mock_batch, \
         patch("agents.job_matching.agent.embed_text") as mock_text, \
         patch("agents.job_matching.agent.cosine_similarity") as mock_cos:
        mock_batch.return_value = np.array([[0.1, 0.9]], dtype="float32")
        mock_text.return_value = np.array([0.9, 0.1], dtype="float32")
        mock_cos.return_value = 0.05

        results = await agent.run(sample_profile, irrelevant_jobs, min_score=0.70)

    assert len(results) == 0


@pytest.mark.asyncio
async def test_results_sorted_by_score_descending(agent, sample_profile, sample_jobs):
    with patch("agents.job_matching.agent.embed_batch") as mock_batch, \
         patch("agents.job_matching.agent.embed_text") as mock_text, \
         patch("agents.job_matching.agent.cosine_similarity") as mock_cos:
        mock_batch.return_value = np.array([[0.95, 0.05], [0.90, 0.10]], dtype="float32")
        mock_text.return_value = np.array([0.95, 0.05], dtype="float32")
        mock_cos.return_value = 0.80

        results = await agent.run(sample_profile, sample_jobs, min_score=0.0)

    scores = [r["match_score"] for r in results]
    assert scores == sorted(scores, reverse=True)


def test_keyword_overlap_full_match(agent):
    score = agent._keyword_overlap("python fastapi postgresql", "python fastapi postgresql")
    assert score == 1.0


def test_keyword_overlap_no_match(agent):
    score = agent._keyword_overlap("python fastapi", "react typescript css")
    assert score == 0.0


@pytest.mark.asyncio
async def test_empty_jobs_list(agent, sample_profile):
    results = await agent.run(sample_profile, [])
    assert results == []
