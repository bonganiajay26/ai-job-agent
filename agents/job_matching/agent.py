"""Agent 3 — Job Matching: semantic + keyword scoring, ≥70% threshold filter."""
from __future__ import annotations

from typing import Any

import numpy as np

from agents.base_agent import BaseAgent
from core.embeddings import cosine_similarity, embed_batch, embed_text


class JobMatchingAgent(BaseAgent):
    name = "JobMatchingAgent"

    WEIGHTS = {
        "semantic": 0.50,   # sentence-transformer cosine similarity
        "skill_overlap": 0.30,  # keyword / skill intersection
        "title_match": 0.20,    # job title similarity
    }

    async def run(
        self,
        candidate_profile: dict[str, Any],
        jobs: list[dict[str, Any]],
        min_score: float = 0.70,
    ) -> list[dict[str, Any]]:
        """Score all jobs and return those ≥ min_score, sorted descending."""
        if not jobs:
            return []

        candidate_text = self._profile_to_text(candidate_profile)
        candidate_skills = {s.lower() for s in candidate_profile.get("skills", [])}
        candidate_title = candidate_profile.get("experience", [{}])[0].get("title", "").lower()

        # Batch embed all job descriptions for efficiency
        job_texts = [f"{j['title']} {j['company']} {j.get('description', '')}" for j in jobs]
        job_vecs = embed_batch(job_texts)
        candidate_vec = embed_text(candidate_text)

        scored = []
        for i, job in enumerate(jobs):
            semantic_score = float(np.dot(candidate_vec, job_vecs[i]))

            job_skills = {s.lower() for s in job.get("skills_required", [])}
            if job_skills:
                skill_score = len(candidate_skills & job_skills) / len(job_skills)
            else:
                skill_score = self._keyword_overlap(candidate_text, job.get("description", ""))

            title_score = cosine_similarity(candidate_title, job["title"].lower())

            composite = (
                semantic_score * self.WEIGHTS["semantic"]
                + skill_score * self.WEIGHTS["skill_overlap"]
                + title_score * self.WEIGHTS["title_match"]
            )

            if composite >= min_score:
                job_with_score = {**job, "match_score": round(composite, 4)}
                scored.append(job_with_score)

        scored.sort(key=lambda x: x["match_score"], reverse=True)
        self.logger.info(f"{len(scored)}/{len(jobs)} jobs passed the ≥{min_score:.0%} threshold")
        return scored

    # ── Private helpers ───────────────────────────────────────────────────────

    def _profile_to_text(self, profile: dict) -> str:
        parts = [
            profile.get("summary", ""),
            " ".join(profile.get("skills", [])),
        ]
        for exp in profile.get("experience", []):
            parts.append(f"{exp.get('title', '')} at {exp.get('company', '')}")
            parts.extend(exp.get("bullets", []))
        for proj in profile.get("projects", []):
            parts.append(proj.get("description", ""))
            parts.extend(proj.get("technologies", []))
        return " ".join(filter(None, parts))

    def _keyword_overlap(self, candidate_text: str, job_text: str) -> float:
        """Fallback: simple word-level Jaccard similarity."""
        if not job_text:
            return 0.0
        c_words = set(candidate_text.lower().split())
        j_words = set(job_text.lower().split())
        intersection = c_words & j_words
        union = c_words | j_words
        return len(intersection) / len(union) if union else 0.0
