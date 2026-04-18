"""Celery tasks — orchestrate the full multi-agent pipeline."""
from __future__ import annotations

import asyncio
from typing import Any

from celery import Celery
from celery.utils.log import get_task_logger
from loguru import logger

from core.config import settings

celery_app = Celery(
    "job_agent",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_routes={
        "tasks.celery_tasks.run_full_pipeline": {"queue": "pipeline"},
        "tasks.celery_tasks.discover_jobs": {"queue": "scraping"},
        "tasks.celery_tasks.apply_to_job": {"queue": "applications"},
    },
    beat_schedule={
        "hourly-pipeline": {
            "task": "tasks.celery_tasks.scheduled_pipeline",
            "schedule": settings.SEARCH_INTERVAL_MINUTES * 60,
        }
    },
)

_task_logger = get_task_logger(__name__)


def _run_async(coro):
    """Run an async coroutine from a synchronous Celery task."""
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


@celery_app.task(bind=True, max_retries=3, name="tasks.celery_tasks.run_full_pipeline")
def run_full_pipeline(
    self,
    search_terms: list[str],
    locations: list[str],
    min_match_score: float = 0.70,
    max_jobs: int = 50,
) -> dict[str, Any]:
    """Full end-to-end pipeline: discover → match → optimize → comply → apply."""

    async def _pipeline():
        from agents import (
            ApplicationAutomationAgent,
            ATSComplianceAgent,
            CoverLetterAgent,
            JobDiscoveryAgent,
            JobMatchingAgent,
            ResumeOptimizationAgent,
            TrackingAnalyticsAgent,
        )
        from core.database import AsyncSessionLocal
        from sqlalchemy import text

        async with AsyncSessionLocal() as db:
            # Load candidate profile
            result = await db.execute(
                text("SELECT * FROM candidate_profiles ORDER BY created_at DESC LIMIT 1")
            )
            profile_row = result.mappings().first()
            if not profile_row:
                return {"error": "No resume uploaded — please upload a resume first"}
            profile = dict(profile_row)

            # 1. Discover jobs
            _task_logger.info("Step 1: Job Discovery")
            discovery = JobDiscoveryAgent()
            jobs = await discovery.execute(search_terms, locations, max_results=max_jobs)
            _task_logger.info(f"Discovered {len(jobs)} jobs")

            # 2. Match jobs
            _task_logger.info("Step 2: Job Matching")
            matcher = JobMatchingAgent()
            matched_jobs = await matcher.execute(profile, jobs, min_score=min_match_score)
            _task_logger.info(f"{len(matched_jobs)} jobs passed threshold")

            # Store jobs in DB
            for job in matched_jobs:
                await db.execute(
                    text("""
                        INSERT INTO jobs (job_id, title, company, location, description, url, platform,
                                         remote, skills_required, match_score, discovered_at)
                        VALUES (:job_id, :title, :company, :location, :description, :url, :platform,
                                :remote, :skills_required::json, :match_score, now())
                        ON CONFLICT (job_id) DO UPDATE SET match_score = EXCLUDED.match_score
                    """),
                    {**job, "skills_required": str(job.get("skills_required", []))},
                )
            await db.commit()

            # 3. For each matched job: optimize → ATS check → cover letter → apply
            tracker = TrackingAnalyticsAgent()
            optimizer = ResumeOptimizationAgent()
            ats = ATSComplianceAgent()
            cl_gen = CoverLetterAgent()
            applicator = ApplicationAutomationAgent()

            submitted = 0
            for job in matched_jobs:
                try:
                    _task_logger.info(f"Processing: {job['title']} @ {job['company']}")

                    opt = await optimizer.execute(profile, job)
                    ats_result = await ats.execute(
                        opt["pdf_path"],
                        job.get("skills_required", []),
                    )

                    if not ats_result["passed"]:
                        _task_logger.warning(f"ATS failed for {job['job_id']} (score={ats_result['score']})")
                        continue

                    cl = await cl_gen.execute(profile, job)
                    app_result = await applicator.execute(
                        job, opt["pdf_path"], cl["pdf_path"], profile
                    )

                    await tracker.log_application(
                        db=db,
                        job=job,
                        resume_version=opt["pdf_path"],
                        cover_letter_path=cl["pdf_path"],
                        status=app_result.get("status", "applied"),
                    )
                    if app_result.get("status") == "applied":
                        submitted += 1

                except Exception as e:
                    _task_logger.error(f"Failed to process {job.get('job_id')}: {e}")
                    continue

            return {
                "jobs_discovered": len(jobs),
                "jobs_matched": len(matched_jobs),
                "applications_submitted": submitted,
            }

    try:
        return _run_async(_pipeline())
    except Exception as exc:
        _task_logger.error(f"Pipeline failed: {exc}")
        raise self.retry(exc=exc, countdown=60)


@celery_app.task(name="tasks.celery_tasks.scheduled_pipeline")
def scheduled_pipeline():
    """Hourly beat task — runs pipeline with last known config."""
    run_full_pipeline.delay(
        search_terms=["Software Engineer", "Python Developer"],
        locations=["Remote"],
        min_match_score=0.70,
        max_jobs=30,
    )
    _task_logger.info("Scheduled pipeline dispatched")
