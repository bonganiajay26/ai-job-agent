"""Agent 6 — Cover Letter Generation: human-like, context-aware letters."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

from agents.base_agent import BaseAgent
from core.config import settings
from core.llm import chat

_SYSTEM = """You are a professional career coach and expert cover letter writer.
Write a compelling, concise cover letter (3–4 paragraphs, ~300 words) that:
1. Opens with a SPECIFIC hook referencing the company's recent news or mission — NOT "I am applying for..."
2. Paragraph 2: connects 2–3 of the candidate's most relevant achievements to the job requirements
3. Paragraph 3: demonstrates knowledge of the company's challenges and how the candidate will help
4. Closes with a confident, specific call to action
5. Tone: confident, professional, human — NOT generic AI boilerplate
6. NEVER use phrases like: "I am writing to express my interest", "passionate about", "team player"

Return ONLY the letter text (no subject line, no placeholders like [Your Name])."""


class CoverLetterAgent(BaseAgent):
    name = "CoverLetterAgent"

    def __init__(self) -> None:
        super().__init__()
        self._output_dir = Path(settings.COVER_LETTERS_DIR)
        self._output_dir.mkdir(parents=True, exist_ok=True)

    async def run(
        self,
        profile: dict[str, Any],
        job: dict[str, Any],
    ) -> dict[str, Any]:
        letter_text = await self._generate(profile, job)
        pdf_path = self._save_pdf(letter_text, profile, job)
        return {
            "text": letter_text,
            "pdf_path": str(pdf_path),
            "job_id": job.get("job_id", ""),
        }

    async def _generate(self, profile: dict, job: dict) -> str:
        achievements = []
        for exp in profile.get("experience", [])[:2]:
            achievements.extend(exp.get("bullets", [])[:3])

        user_prompt = (
            f"CANDIDATE NAME: {profile.get('name', '')}\n"
            f"CANDIDATE SUMMARY: {profile.get('summary', '')}\n"
            f"TOP SKILLS: {', '.join(profile.get('skills', [])[:12])}\n"
            f"KEY ACHIEVEMENTS:\n" + "\n".join(f"- {a}" for a in achievements[:6])
            + f"\n\nJOB TITLE: {job.get('title', '')}\n"
            f"COMPANY: {job.get('company', '')}\n"
            f"JOB DESCRIPTION:\n{job.get('description', '')[:3000]}"
        )
        return await chat(system=_SYSTEM, user=user_prompt, temperature=0.7, max_tokens=800)

    def _save_pdf(self, text: str, profile: dict, job: dict) -> Path:
        safe_company = "".join(c for c in job.get("company", "company") if c.isalnum() or c in "-_")
        filename = f"cover_letter_{safe_company}_{job.get('job_id', 'job')}.pdf"
        path = self._output_dir / filename

        doc = SimpleDocTemplate(str(path), pagesize=LETTER)
        styles = getSampleStyleSheet()
        story = [
            Paragraph(f"<b>{profile.get('name', '')}</b>", styles["Title"]),
            Paragraph(
                " | ".join(filter(None, [profile.get("email"), profile.get("phone")])),
                styles["Normal"],
            ),
            Spacer(1, 20),
            Paragraph(f"<b>{job.get('company', '')}</b>", styles["Heading2"]),
            Paragraph(f"Re: {job.get('title', '')} Position", styles["Normal"]),
            Spacer(1, 16),
        ]
        for para in text.split("\n\n"):
            if para.strip():
                story.append(Paragraph(para.strip(), styles["Normal"]))
                story.append(Spacer(1, 10))

        doc.build(story)
        return path
