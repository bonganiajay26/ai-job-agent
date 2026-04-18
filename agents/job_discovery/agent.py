"""Agent 2 — Job Discovery: scrape multiple job portals concurrently."""
from __future__ import annotations

import asyncio
import random
from dataclasses import dataclass, field
from typing import Any, List

import httpx
from bs4 import BeautifulSoup
from fake_useragent import UserAgent
from loguru import logger
from playwright.async_api import async_playwright
from tenacity import retry, stop_after_attempt, wait_exponential

from agents.base_agent import BaseAgent
from core.config import settings
from core.embeddings import upsert

ua = UserAgent()


@dataclass
class JobListing:
    job_id: str
    title: str
    company: str
    location: str
    description: str
    url: str
    platform: str
    salary_min: int | None = None
    salary_max: int | None = None
    job_type: str = "full-time"
    remote: bool = False
    skills_required: list[str] = field(default_factory=list)
    posted_date: str = ""


class JobDiscoveryAgent(BaseAgent):
    name = "JobDiscoveryAgent"

    async def run(
        self,
        search_terms: list[str],
        locations: list[str],
        max_results: int = settings.MAX_JOBS_PER_RUN,
    ) -> list[dict[str, Any]]:
        tasks = []
        for term in search_terms:
            for loc in locations:
                tasks.append(self._search_indeed(term, loc))
                tasks.append(self._search_remoteok(term))
                tasks.append(self._search_weworkremotely(term))

        results = await asyncio.gather(*tasks, return_exceptions=True)
        jobs: list[JobListing] = []
        for r in results:
            if isinstance(r, Exception):
                logger.warning(f"Scraper error: {r}")
                continue
            jobs.extend(r)

        unique_jobs = self._deduplicate(jobs)[:max_results]
        self.logger.info(f"Discovered {len(unique_jobs)} unique jobs")

        for job in unique_jobs:
            upsert(
                doc_id=f"job_{job.job_id}",
                text=f"{job.title} {job.company} {job.description}",
                meta={"type": "job", "platform": job.platform, "url": job.url},
            )

        return [vars(j) for j in unique_jobs]

    # ── Scrapers ──────────────────────────────────────────────────────────────

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(min=2, max=8))
    async def _search_indeed(self, query: str, location: str) -> list[JobListing]:
        jobs = []
        url = (
            f"https://www.indeed.com/jobs"
            f"?q={query.replace(' ', '+')}&l={location.replace(' ', '+')}&limit=25"
        )
        headers = {"User-Agent": ua.random}
        async with httpx.AsyncClient(headers=headers, timeout=20) as client:
            resp = await client.get(url)
            resp.raise_for_status()

        soup = BeautifulSoup(resp.text, "lxml")
        cards = soup.select("div.job_seen_beacon")

        for card in cards:
            try:
                title_el = card.select_one("h2.jobTitle span")
                company_el = card.select_one("span.companyName")
                location_el = card.select_one("div.companyLocation")
                snippet_el = card.select_one("div.job-snippet")
                link_el = card.select_one("a[data-jk]")

                if not title_el or not link_el:
                    continue

                job_id = link_el.get("data-jk", "")
                jobs.append(
                    JobListing(
                        job_id=f"indeed_{job_id}",
                        title=title_el.get_text(strip=True),
                        company=company_el.get_text(strip=True) if company_el else "",
                        location=location_el.get_text(strip=True) if location_el else location,
                        description=snippet_el.get_text(strip=True) if snippet_el else "",
                        url=f"https://www.indeed.com/viewjob?jk={job_id}",
                        platform="indeed",
                    )
                )
            except Exception as e:
                logger.debug(f"Indeed card parse error: {e}")

        await asyncio.sleep(settings.SCRAPING_DELAY_SECONDS + random.uniform(0, 1))
        return jobs

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(min=2, max=8))
    async def _search_remoteok(self, query: str) -> list[JobListing]:
        url = f"https://remoteok.com/api?tag={query.replace(' ', '%20')}"
        headers = {"User-Agent": ua.random}
        async with httpx.AsyncClient(headers=headers, timeout=20) as client:
            resp = await client.get(url)
            resp.raise_for_status()

        data = resp.json()
        jobs = []
        for item in data[1:26]:  # skip first meta element
            if not isinstance(item, dict):
                continue
            jobs.append(
                JobListing(
                    job_id=f"remoteok_{item.get('id', '')}",
                    title=item.get("position", ""),
                    company=item.get("company", ""),
                    location="Remote",
                    description=BeautifulSoup(item.get("description", ""), "lxml").get_text(),
                    url=item.get("url", ""),
                    platform="remoteok",
                    remote=True,
                    skills_required=item.get("tags", []),
                )
            )
        await asyncio.sleep(settings.SCRAPING_DELAY_SECONDS)
        return jobs

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(min=2, max=8))
    async def _search_weworkremotely(self, query: str) -> list[JobListing]:
        url = "https://weworkremotely.com/remote-jobs.rss"
        headers = {"User-Agent": ua.random}
        async with httpx.AsyncClient(headers=headers, timeout=20) as client:
            resp = await client.get(url)
            resp.raise_for_status()

        soup = BeautifulSoup(resp.text, "xml")
        jobs = []
        for item in soup.find_all("item"):
            title = item.find("title")
            link = item.find("link")
            desc = item.find("description")
            if not title:
                continue
            title_text = title.get_text(strip=True)
            if query.lower() not in title_text.lower():
                continue
            jobs.append(
                JobListing(
                    job_id=f"wwr_{abs(hash(title_text))}",
                    title=title_text,
                    company="",
                    location="Remote",
                    description=BeautifulSoup(desc.get_text() if desc else "", "lxml").get_text(),
                    url=link.get_text(strip=True) if link else "",
                    platform="weworkremotely",
                    remote=True,
                )
            )
        await asyncio.sleep(settings.SCRAPING_DELAY_SECONDS)
        return jobs

    def _deduplicate(self, jobs: list[JobListing]) -> list[JobListing]:
        seen: set[str] = set()
        unique = []
        for job in jobs:
            key = f"{job.title.lower()}_{job.company.lower()}"
            if key not in seen:
                seen.add(key)
                unique.append(job)
        return unique
