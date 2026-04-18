"""Agent 1 — Resume Analysis: parse PDF/DOCX → structured candidate profile."""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import fitz  # PyMuPDF
import spacy
from docx import Document

from agents.base_agent import BaseAgent
from core.embeddings import upsert
from core.llm import chat

_SYSTEM_PROMPT = """You are an expert resume parser. Extract structured information from the resume text provided.
Return a JSON object with these exact keys:
{
  "name": "",
  "email": "",
  "phone": "",
  "location": "",
  "linkedin": "",
  "github": "",
  "summary": "",
  "skills": [],
  "experience": [
    {"title": "", "company": "", "duration": "", "start_date": "", "end_date": "", "bullets": []}
  ],
  "education": [
    {"degree": "", "institution": "", "graduation_year": "", "gpa": ""}
  ],
  "certifications": [],
  "projects": [
    {"name": "", "description": "", "technologies": []}
  ],
  "languages": [],
  "years_of_experience": 0
}
Return ONLY valid JSON. No markdown fences."""


class ResumeAnalysisAgent(BaseAgent):
    name = "ResumeAnalysisAgent"

    def __init__(self) -> None:
        super().__init__()
        try:
            self._nlp = spacy.load("en_core_web_sm")
        except OSError:
            self._nlp = None
            self.logger.warning("spaCy model not found — NER disabled")

    async def run(self, file_path: str | Path) -> dict[str, Any]:
        path = Path(file_path)
        raw_text = self._extract_text(path)
        profile = await self._parse_with_llm(raw_text)
        profile["raw_text"] = raw_text
        profile["file_path"] = str(path)

        # Store embedding for semantic matching later
        embed_text = self._build_embed_text(profile)
        upsert("candidate_profile", embed_text, {"type": "candidate", "name": profile.get("name", "")})

        self.logger.info(f"Parsed resume for: {profile.get('name', 'Unknown')}")
        return profile

    # ── Private helpers ───────────────────────────────────────────────────────

    def _extract_text(self, path: Path) -> str:
        if path.suffix.lower() == ".pdf":
            return self._extract_pdf(path)
        elif path.suffix.lower() in (".docx", ".doc"):
            return self._extract_docx(path)
        else:
            return path.read_text(encoding="utf-8", errors="ignore")

    def _extract_pdf(self, path: Path) -> str:
        doc = fitz.open(str(path))
        pages = [page.get_text() for page in doc]
        doc.close()
        return "\n".join(pages)

    def _extract_docx(self, path: Path) -> str:
        doc = Document(str(path))
        return "\n".join(p.text for p in doc.paragraphs)

    async def _parse_with_llm(self, text: str) -> dict[str, Any]:
        # Truncate to fit context window
        truncated = text[:12000]
        raw = await chat(system=_SYSTEM_PROMPT, user=truncated, temperature=0.1)
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            # Attempt to extract JSON from partial response
            match = re.search(r"\{.*\}", raw, re.DOTALL)
            if match:
                return json.loads(match.group())
            self.logger.error("Failed to parse LLM JSON response")
            return {}

    def _build_embed_text(self, profile: dict) -> str:
        parts = [
            profile.get("summary", ""),
            " ".join(profile.get("skills", [])),
        ]
        for exp in profile.get("experience", []):
            parts.append(f"{exp.get('title', '')} at {exp.get('company', '')}")
            parts.extend(exp.get("bullets", []))
        return " ".join(filter(None, parts))
