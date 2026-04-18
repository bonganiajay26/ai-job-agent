"""Agent 7 — Application Automation: browser automation via Playwright."""
from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Any

from playwright.async_api import Browser, BrowserContext, Page, async_playwright

from agents.base_agent import BaseAgent
from core.config import settings


class ApplicationAutomationAgent(BaseAgent):
    name = "ApplicationAutomationAgent"

    async def run(
        self,
        job: dict[str, Any],
        resume_pdf_path: str,
        cover_letter_pdf_path: str,
        profile: dict[str, Any],
    ) -> dict[str, Any]:
        result = {
            "job_id": job.get("job_id", ""),
            "status": "failed",
            "method": "automation",
            "error": None,
        }

        try:
            async with async_playwright() as p:
                browser = await p.chromium.launch(
                    headless=True,
                    args=["--no-sandbox", "--disable-dev-shm-usage"],
                )
                context = await browser.new_context(
                    user_agent=(
                        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                        "AppleWebKit/537.36 (KHTML, like Gecko) "
                        "Chrome/120.0.0.0 Safari/537.36"
                    ),
                    viewport={"width": 1366, "height": 768},
                )

                platform = job.get("platform", "")
                url = job.get("url", "")

                if platform == "remoteok":
                    result = await self._apply_generic(
                        context, url, resume_pdf_path, cover_letter_pdf_path, profile
                    )
                else:
                    result = await self._apply_generic(
                        context, url, resume_pdf_path, cover_letter_pdf_path, profile
                    )

                await browser.close()
        except Exception as e:
            result["error"] = str(e)
            self.logger.error(f"Application failed for {job.get('job_id')}: {e}")

        return result

    async def _apply_generic(
        self,
        context: BrowserContext,
        url: str,
        resume_path: str,
        cover_letter_path: str,
        profile: dict,
    ) -> dict[str, Any]:
        """Generic Playwright flow — detects common apply form patterns."""
        page = await context.new_page()
        result = {"status": "failed", "method": "automation", "url": url}

        try:
            await page.goto(url, wait_until="domcontentloaded", timeout=30000)
            await asyncio.sleep(2)

            # Look for "Apply" / "Easy Apply" button
            apply_button = await self._find_apply_button(page)
            if not apply_button:
                result["status"] = "skipped"
                result["reason"] = "No apply button found"
                return result

            await apply_button.click()
            await asyncio.sleep(2)

            # Fill common fields
            await self._fill_text_field(page, ["input[name*='name']", "[placeholder*='Full name']"], profile.get("name", ""))
            await self._fill_text_field(page, ["input[name*='email']", "[placeholder*='Email']"], profile.get("email", ""))
            await self._fill_text_field(page, ["input[name*='phone']", "[placeholder*='Phone']"], profile.get("phone", ""))
            await self._fill_text_field(page, ["input[name*='linkedin']", "[placeholder*='LinkedIn']"], profile.get("linkedin", ""))

            # Upload resume
            file_inputs = await page.query_selector_all("input[type='file']")
            if file_inputs:
                await file_inputs[0].set_input_files(resume_path)
                self.logger.info("Resume uploaded")
            if len(file_inputs) > 1:
                await file_inputs[1].set_input_files(cover_letter_path)
                self.logger.info("Cover letter uploaded")

            # Submit
            submit = await page.query_selector("button[type='submit'], input[type='submit']")
            if submit:
                await submit.click()
                await asyncio.sleep(3)
                result["status"] = "applied"
            else:
                result["status"] = "partial"
                result["reason"] = "Submit button not found"

        except Exception as e:
            result["error"] = str(e)
        finally:
            await page.close()

        return result

    async def _find_apply_button(self, page: Page):
        selectors = [
            "a:has-text('Apply Now')",
            "button:has-text('Apply Now')",
            "a:has-text('Easy Apply')",
            "button:has-text('Apply')",
            "[data-control-name='jobdetails_topcard_inapply']",
        ]
        for sel in selectors:
            btn = await page.query_selector(sel)
            if btn:
                return btn
        return None

    async def _fill_text_field(
        self, page: Page, selectors: list[str], value: str
    ) -> None:
        if not value:
            return
        for sel in selectors:
            field = await page.query_selector(sel)
            if field:
                await field.fill(value)
                return
