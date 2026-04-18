"""Agent 4 — Resume Optimization: tailor resume per job via GPT-4o."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from jinja2 import Environment, FileSystemLoader
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

from agents.base_agent import BaseAgent
from core.config import settings
from core.llm import chat

_SYSTEM = """You are an expert resume writer and ATS optimization specialist.
Given a candidate's base profile and a job description, rewrite the resume to:
1. Align skill keywords with job requirements (never fabricate experience)
2. Reorder bullet points to prioritize most relevant achievements
3. Adjust the professional summary to mirror the job posting language
4. Quantify achievements where possible
5. Keep all content truthful — only rephrase and reorder

Return a JSON object in the same schema as the input profile, with updated fields:
summary, skills, experience (bullets rewritten), projects.
Return ONLY valid JSON."""


class ResumeOptimizationAgent(BaseAgent):
    name = "ResumeOptimizationAgent"

    def __init__(self) -> None:
        super().__init__()
        self._output_dir = Path(settings.RESUME_VERSIONS_DIR)
        self._output_dir.mkdir(parents=True, exist_ok=True)

    async def run(
        self,
        profile: dict[str, Any],
        job: dict[str, Any],
    ) -> dict[str, Any]:
        optimized_profile = await self._optimize_with_llm(profile, job)
        pdf_path = self._generate_pdf(optimized_profile, job)
        return {
            "profile": optimized_profile,
            "pdf_path": str(pdf_path),
            "job_id": job.get("job_id", ""),
        }

    async def _optimize_with_llm(
        self, profile: dict, job: dict
    ) -> dict[str, Any]:
        user_prompt = (
            f"CANDIDATE PROFILE:\n{json.dumps(profile, indent=2)}\n\n"
            f"JOB TITLE: {job.get('title', '')}\n"
            f"COMPANY: {job.get('company', '')}\n"
            f"JOB DESCRIPTION:\n{job.get('description', '')[:4000]}"
        )
        raw = await chat(system=_SYSTEM, user=user_prompt, temperature=0.2, max_tokens=3000)
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            self.logger.warning("LLM returned invalid JSON — using base profile")
            return profile

    def _generate_pdf(self, profile: dict, job: dict) -> Path:
        safe_company = "".join(c for c in job.get("company", "company") if c.isalnum() or c in "-_")
        safe_title = "".join(c for c in job.get("title", "role") if c.isalnum() or c in "-_")
        filename = f"{profile.get('name', 'resume').replace(' ', '_')}_{safe_company}_{safe_title}.pdf"
        pdf_path = self._output_dir / filename

        doc = SimpleDocTemplate(str(pdf_path), pagesize=LETTER)
        styles = getSampleStyleSheet()
        story = []

        # Header
        story.append(Paragraph(f"<b>{profile.get('name', '')}</b>", styles["Title"]))
        contact = " | ".join(filter(None, [
            profile.get("email", ""),
            profile.get("phone", ""),
            profile.get("location", ""),
            profile.get("linkedin", ""),
        ]))
        story.append(Paragraph(contact, styles["Normal"]))
        story.append(Spacer(1, 12))

        # Summary
        if profile.get("summary"):
            story.append(Paragraph("<b>PROFESSIONAL SUMMARY</b>", styles["Heading2"]))
            story.append(Paragraph(profile["summary"], styles["Normal"]))
            story.append(Spacer(1, 8))

        # Skills
        if profile.get("skills"):
            story.append(Paragraph("<b>SKILLS</b>", styles["Heading2"]))
            story.append(Paragraph(", ".join(profile["skills"]), styles["Normal"]))
            story.append(Spacer(1, 8))

        # Experience
        if profile.get("experience"):
            story.append(Paragraph("<b>EXPERIENCE</b>", styles["Heading2"]))
            for exp in profile["experience"]:
                story.append(Paragraph(
                    f"<b>{exp.get('title', '')}</b> — {exp.get('company', '')} ({exp.get('duration', '')})",
                    styles["Heading3"],
                ))
                for bullet in exp.get("bullets", []):
                    story.append(Paragraph(f"• {bullet}", styles["Normal"]))
            story.append(Spacer(1, 8))

        # Education
        if profile.get("education"):
            story.append(Paragraph("<b>EDUCATION</b>", styles["Heading2"]))
            for edu in profile["education"]:
                story.append(Paragraph(
                    f"{edu.get('degree', '')} — {edu.get('institution', '')} ({edu.get('graduation_year', '')})",
                    styles["Normal"],
                ))

        doc.build(story)
        return pdf_path
