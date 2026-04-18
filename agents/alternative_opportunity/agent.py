"""Agent 10 — Alternative Opportunity: discover similar companies & roles."""
from __future__ import annotations

import json
from typing import Any

from agents.base_agent import BaseAgent
from core.llm import chat

_SYSTEM = """You are a career strategist and talent market analyst.
Given a job listing, identify alternative opportunities. Return JSON:
{
  "similar_companies": [
    {"name": "", "reason": "", "careers_url": "", "size": "startup|mid|enterprise"}
  ],
  "competitor_companies": [
    {"name": "", "relationship": "direct_competitor|adjacent", "careers_url": ""}
  ],
  "related_roles": [
    {"title": "", "why_relevant": "", "typical_skills": []}
  ],
  "search_queries": ["additional job search query strings to try"]
}
Return ONLY valid JSON. For careers_url, use realistic but not fabricated URLs."""


class AlternativeOpportunityAgent(BaseAgent):
    name = "AlternativeOpportunityAgent"

    async def run(self, job: dict[str, Any]) -> dict[str, Any]:
        user_prompt = (
            f"JOB TITLE: {job.get('title', '')}\n"
            f"COMPANY: {job.get('company', '')}\n"
            f"INDUSTRY/DESCRIPTION:\n{job.get('description', '')[:2000]}"
        )
        raw = await chat(system=_SYSTEM, user=user_prompt, temperature=0.5, max_tokens=1000)
        try:
            result = json.loads(raw)
        except json.JSONDecodeError:
            result = {"raw": raw}
        result["source_job_id"] = job.get("job_id", "")
        result["source_company"] = job.get("company", "")
        return result
