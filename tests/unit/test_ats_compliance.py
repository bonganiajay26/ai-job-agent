"""Unit tests for ATS Compliance Agent."""
import pytest
from pathlib import Path
from unittest.mock import MagicMock, patch

from agents.ats_compliance.agent import ATSComplianceAgent


@pytest.fixture
def agent():
    return ATSComplianceAgent()


def test_keyword_coverage_all_present(agent):
    report = {"score": 100, "issues": [], "warnings": [], "keyword_coverage": {}}
    text = "I have experience with Python FastAPI PostgreSQL Docker"
    keywords = ["Python", "FastAPI", "PostgreSQL"]
    agent._check_keyword_coverage(text, keywords, report)

    assert all(report["keyword_coverage"].values())
    assert report["score"] == 100  # no penalty


def test_keyword_coverage_missing(agent):
    report = {"score": 100, "issues": [], "warnings": [], "keyword_coverage": {}}
    text = "I have experience with Python"
    keywords = ["Python", "Kubernetes", "Terraform"]
    agent._check_keyword_coverage(text, keywords, report)

    missing = [k for k, v in report["keyword_coverage"].items() if not v]
    assert "Kubernetes" in missing
    assert "Terraform" in missing
    assert report["score"] < 100


def test_contact_info_missing_email(agent):
    report = {"score": 100, "issues": [], "warnings": []}
    agent._check_contact_info("No contact info here just text", report)
    assert any("email" in i.lower() for i in report["issues"])
    assert report["score"] < 100


def test_contact_info_valid(agent):
    report = {"score": 100, "issues": [], "warnings": []}
    agent._check_contact_info("jane@example.com +1 (555) 123-4567", report)
    assert not any("email" in i.lower() for i in report["issues"])


def test_section_headers_missing(agent):
    report = {"score": 100, "issues": [], "warnings": []}
    agent._check_section_headers("Just some text without proper sections", report)
    assert len(report["issues"]) >= 3  # experience, education, skills all missing


def test_section_headers_present(agent):
    report = {"score": 100, "issues": [], "warnings": []}
    text = "EXPERIENCE\nSoftware Engineer\nEDUCATION\nBS CS\nSKILLS\nPython"
    agent._check_section_headers(text, report)
    assert report["score"] == 100


def test_check_length_too_short(agent):
    report = {"score": 100, "issues": [], "warnings": []}
    agent._check_length("short text", report)
    assert len(report["warnings"]) > 0


@pytest.mark.asyncio
async def test_run_returns_passed_false_on_empty_pdf(agent, tmp_path):
    fake_pdf = tmp_path / "empty.pdf"
    fake_pdf.write_bytes(b"")  # invalid PDF

    with patch.object(agent, "_parse_pdf", return_value=("", set())):
        result = await agent.run(str(fake_pdf), ["Python"])

    assert result["passed"] is False
    assert result["score"] == 0
