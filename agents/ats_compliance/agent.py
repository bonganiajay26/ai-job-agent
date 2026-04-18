"""Agent 5 — ATS Compliance: simulate ATS parsing, detect issues, score resume."""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import fitz  # PyMuPDF

from agents.base_agent import BaseAgent

# ATS-hostile patterns
_PROBLEMATIC_FONTS = {"Symbol", "Webdings", "Wingdings"}
_MAX_COLUMNS = 1  # single-column preferred by most ATS
_MIN_KEYWORD_DENSITY = 0.02  # 2% of total words


class ATSComplianceAgent(BaseAgent):
    name = "ATSComplianceAgent"

    async def run(
        self,
        pdf_path: str | Path,
        job_keywords: list[str],
    ) -> dict[str, Any]:
        path = Path(pdf_path)
        report = {
            "pdf_path": str(path),
            "score": 100,
            "issues": [],
            "warnings": [],
            "keyword_coverage": {},
            "passed": False,
        }

        text, fonts = self._parse_pdf(path)
        if not text:
            report["issues"].append("PDF could not be parsed — may be image-based or encrypted")
            report["score"] = 0
            return report

        # Run all checks
        self._check_fonts(fonts, report)
        self._check_tables_and_columns(path, report)
        self._check_contact_info(text, report)
        self._check_section_headers(text, report)
        self._check_keyword_coverage(text, job_keywords, report)
        self._check_length(text, report)
        self._check_special_chars(text, report)

        report["passed"] = report["score"] >= 70
        return report

    # ── Checks ────────────────────────────────────────────────────────────────

    def _parse_pdf(self, path: Path) -> tuple[str, set[str]]:
        try:
            doc = fitz.open(str(path))
            text_parts = []
            fonts: set[str] = set()
            for page in doc:
                text_parts.append(page.get_text())
                for _, _, font_name, *_ in page.get_fonts():
                    fonts.add(font_name)
            doc.close()
            return "\n".join(text_parts), fonts
        except Exception as e:
            self.logger.error(f"PDF parse failed: {e}")
            return "", set()

    def _check_fonts(self, fonts: set[str], report: dict) -> None:
        bad = fonts & _PROBLEMATIC_FONTS
        if bad:
            report["issues"].append(f"Non-standard fonts detected: {bad} — replace with Arial, Calibri, or Times New Roman")
            report["score"] -= 15

    def _check_tables_and_columns(self, path: Path, report: dict) -> None:
        try:
            doc = fitz.open(str(path))
            for page in doc:
                # Heuristic: many separate text blocks suggest multi-column layout
                blocks = page.get_text("blocks")
                x_positions = [b[0] for b in blocks if b[4].strip()]
                if len(set(round(x / 50) for x in x_positions)) > 3:
                    report["warnings"].append(
                        "Multi-column layout detected — some ATS systems parse columns incorrectly"
                    )
                    report["score"] -= 5
                    break
            doc.close()
        except Exception:
            pass

    def _check_contact_info(self, text: str, report: dict) -> None:
        if not re.search(r"[\w.+-]+@[\w-]+\.\w+", text):
            report["issues"].append("No email address found")
            report["score"] -= 10
        if not re.search(r"\+?[\d\s\-().]{10,}", text):
            report["warnings"].append("No phone number detected")
            report["score"] -= 5

    def _check_section_headers(self, text: str, report: dict) -> None:
        required_sections = ["experience", "education", "skills"]
        text_lower = text.lower()
        for section in required_sections:
            if section not in text_lower:
                report["issues"].append(f"Missing section header: '{section.upper()}'")
                report["score"] -= 10

    def _check_keyword_coverage(
        self, text: str, keywords: list[str], report: dict
    ) -> None:
        text_lower = text.lower()
        words = text_lower.split()
        total_words = len(words) or 1
        coverage = {}
        missing = []
        for kw in keywords:
            found = kw.lower() in text_lower
            coverage[kw] = found
            if not found:
                missing.append(kw)
        report["keyword_coverage"] = coverage
        if missing:
            report["warnings"].append(f"Missing keywords: {missing}")
            penalty = min(20, len(missing) * 3)
            report["score"] -= penalty

    def _check_length(self, text: str, report: dict) -> None:
        words = len(text.split())
        if words < 200:
            report["warnings"].append("Resume appears too short (< 200 words)")
            report["score"] -= 5
        elif words > 1200:
            report["warnings"].append("Resume may be too long for ATS (> 1200 words)")

    def _check_special_chars(self, text: str, report: dict) -> None:
        problematic = re.findall(r"[^\x00-\x7F]", text)
        if len(problematic) > 10:
            report["warnings"].append(
                f"Found {len(problematic)} non-ASCII characters — may confuse ATS parsers"
            )
            report["score"] -= 5
