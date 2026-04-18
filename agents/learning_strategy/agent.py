"""Agent 9 — Learning & Strategy: analyze rejections, identify skill gaps, recommend upskilling."""
from __future__ import annotations

import json
from collections import Counter
from typing import Any

from agents.base_agent import BaseAgent
from core.llm import chat

_SYSTEM = """You are a career development coach and data analyst.
Given an application history and candidate profile, analyze patterns and return a JSON report:
{
  "skill_gaps": ["skill that appeared in rejected jobs but candidate lacks"],
  "missing_certifications": [],
  "recommended_courses": [{"title": "", "platform": "", "url": "", "priority": "high|medium|low"}],
  "portfolio_projects": [{"idea": "", "technologies": [], "impact": ""}],
  "strategy_adjustments": ["e.g. target mid-size startups over enterprise"],
  "title_recommendations": ["better-fit job titles to search for"],
  "summary": "2-sentence plain-English summary of findings"
}
Return ONLY valid JSON."""


class LearningStrategyAgent(BaseAgent):
    name = "LearningStrategyAgent"

    async def run(
        self,
        profile: dict[str, Any],
        applications: list[dict[str, Any]],
    ) -> dict[str, Any]:
        if not applications:
            return {"summary": "No application history yet — check back after submitting applications."}

        rejection_analysis = self._analyze_rejections(applications)
        recommendations = await self._get_llm_recommendations(profile, applications, rejection_analysis)
        recommendations["rejection_analysis"] = rejection_analysis
        return recommendations

    def _analyze_rejections(self, applications: list[dict]) -> dict[str, Any]:
        rejected = [a for a in applications if a.get("status") == "rejected"]
        interviewed = [a for a in applications if a.get("status") in ("interview", "offer")]

        rejected_companies = Counter(a.get("company", "") for a in rejected)
        rejected_platforms = Counter(a.get("platform", "") for a in rejected)

        # Score distribution
        rejected_scores = [a.get("match_score", 0) for a in rejected if a.get("match_score")]
        interview_scores = [a.get("match_score", 0) for a in interviewed if a.get("match_score")]

        return {
            "total_rejected": len(rejected),
            "total_interviewed": len(interviewed),
            "rejection_rate": len(rejected) / len(applications) if applications else 0,
            "avg_rejected_score": sum(rejected_scores) / len(rejected_scores) if rejected_scores else 0,
            "avg_interview_score": sum(interview_scores) / len(interview_scores) if interview_scores else 0,
            "top_rejected_companies": dict(rejected_companies.most_common(5)),
            "top_rejected_platforms": dict(rejected_platforms.most_common(3)),
        }

    async def _get_llm_recommendations(
        self,
        profile: dict,
        applications: list[dict],
        analysis: dict,
    ) -> dict[str, Any]:
        recent_apps = applications[-20:]  # last 20 for context
        user_prompt = (
            f"CANDIDATE PROFILE:\n{json.dumps(profile, indent=2)[:2000]}\n\n"
            f"REJECTION ANALYSIS:\n{json.dumps(analysis, indent=2)}\n\n"
            f"RECENT APPLICATIONS (last 20):\n"
            + "\n".join(
                f"- {a.get('title')} at {a.get('company')} | Score: {a.get('match_score', 'N/A')} | Status: {a.get('status')}"
                for a in recent_apps
            )
        )
        raw = await chat(system=_SYSTEM, user=user_prompt, temperature=0.4, max_tokens=1500)
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            return {"summary": raw, "error": "Could not parse structured recommendations"}
