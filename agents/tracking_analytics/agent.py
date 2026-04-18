"""Agent 8 — Tracking & Analytics: application DB, KPIs, trend reporting."""
from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

import pandas as pd
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from agents.base_agent import BaseAgent


class TrackingAnalyticsAgent(BaseAgent):
    name = "TrackingAnalyticsAgent"

    async def run(self, db: AsyncSession) -> dict[str, Any]:
        """Generate a full analytics summary from the application database."""
        raw = await self._fetch_applications(db)
        if not raw:
            return {"message": "No applications found"}

        df = pd.DataFrame(raw)
        return self._compute_kpis(df)

    async def log_application(
        self,
        db: AsyncSession,
        job: dict[str, Any],
        resume_version: str,
        cover_letter_path: str,
        status: str = "applied",
    ) -> None:
        await db.execute(
            text("""
                INSERT INTO applications
                    (job_id, company, title, platform, applied_at,
                     resume_version, match_score, cover_letter_path, status)
                VALUES
                    (:job_id, :company, :title, :platform, :applied_at,
                     :resume_version, :match_score, :cover_letter_path, :status)
                ON CONFLICT (job_id) DO UPDATE
                    SET status = EXCLUDED.status,
                        updated_at = now()
            """),
            {
                "job_id": job.get("job_id", ""),
                "company": job.get("company", ""),
                "title": job.get("title", ""),
                "platform": job.get("platform", ""),
                "applied_at": datetime.utcnow(),
                "resume_version": resume_version,
                "match_score": job.get("match_score", 0.0),
                "cover_letter_path": cover_letter_path,
                "status": status,
            },
        )
        await db.commit()

    async def update_status(
        self, db: AsyncSession, job_id: str, status: str
    ) -> None:
        await db.execute(
            text("UPDATE applications SET status=:status, updated_at=now() WHERE job_id=:job_id"),
            {"job_id": job_id, "status": status},
        )
        await db.commit()

    async def _fetch_applications(self, db: AsyncSession) -> list[dict]:
        result = await db.execute(
            text("SELECT * FROM applications ORDER BY applied_at DESC")
        )
        rows = result.mappings().all()
        return [dict(r) for r in rows]

    def _compute_kpis(self, df: pd.DataFrame) -> dict[str, Any]:
        total = len(df)
        status_counts = df["status"].value_counts().to_dict()

        interview_count = status_counts.get("interview", 0) + status_counts.get("offer", 0)
        rejection_count = status_counts.get("rejected", 0)

        interview_rate = interview_count / total if total else 0
        rejection_rate = rejection_count / total if total else 0
        response_rate = (total - status_counts.get("applied", 0)) / total if total else 0

        # Response time in days (applied → first status change)
        if "applied_at" in df.columns and "updated_at" in df.columns:
            responded = df[df["status"] != "applied"].copy()
            if len(responded):
                responded["response_days"] = (
                    pd.to_datetime(responded["updated_at"])
                    - pd.to_datetime(responded["applied_at"])
                ).dt.days
                avg_response_days = responded["response_days"].mean()
            else:
                avg_response_days = None
        else:
            avg_response_days = None

        # Best platforms
        platform_stats = (
            df.groupby("platform")
            .agg(total=("job_id", "count"), interviews=("status", lambda s: (s == "interview").sum()))
            .assign(rate=lambda x: x["interviews"] / x["total"])
            .sort_values("rate", ascending=False)
            .to_dict("index")
        )

        # Top resume versions
        resume_stats = (
            df.groupby("resume_version")
            .agg(applications=("job_id", "count"), interviews=("status", lambda s: (s == "interview").sum()))
            .assign(rate=lambda x: x["interviews"] / x["applications"])
            .sort_values("rate", ascending=False)
            .head(5)
            .to_dict("index")
        )

        # Applications over time (last 30 days)
        df["applied_date"] = pd.to_datetime(df["applied_at"]).dt.date
        cutoff = (datetime.utcnow() - timedelta(days=30)).date()
        timeline = (
            df[df["applied_date"] >= cutoff]
            .groupby("applied_date")
            .size()
            .to_dict()
        )
        timeline = {str(k): int(v) for k, v in timeline.items()}

        return {
            "total_applications": total,
            "status_breakdown": status_counts,
            "interview_rate": round(interview_rate, 4),
            "rejection_rate": round(rejection_rate, 4),
            "response_rate": round(response_rate, 4),
            "avg_response_days": round(avg_response_days, 1) if avg_response_days else None,
            "avg_match_score": round(df["match_score"].mean(), 4) if "match_score" in df else None,
            "platform_performance": platform_stats,
            "best_resume_versions": resume_stats,
            "applications_timeline": timeline,
        }
