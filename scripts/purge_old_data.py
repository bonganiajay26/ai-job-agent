#!/usr/bin/env python3
"""Purge applications and jobs older than N days."""
import argparse
import asyncio
from datetime import datetime, timedelta

from sqlalchemy import text

from core.database import AsyncSessionLocal


async def purge(days: int, dry_run: bool) -> None:
    cutoff = datetime.utcnow() - timedelta(days=days)
    async with AsyncSessionLocal() as db:
        apps = await db.execute(
            text("SELECT COUNT(*) FROM applications WHERE applied_at < :cutoff"),
            {"cutoff": cutoff},
        )
        jobs = await db.execute(
            text("SELECT COUNT(*) FROM jobs WHERE discovered_at < :cutoff"),
            {"cutoff": cutoff},
        )
        app_count = apps.scalar()
        job_count = jobs.scalar()

        print(f"Applications to purge: {app_count}")
        print(f"Jobs to purge: {job_count}")

        if dry_run:
            print("Dry-run mode — no changes made.")
            return

        await db.execute(
            text("DELETE FROM applications WHERE applied_at < :cutoff"), {"cutoff": cutoff}
        )
        await db.execute(
            text("DELETE FROM jobs WHERE discovered_at < :cutoff"), {"cutoff": cutoff}
        )
        await db.commit()
        print(f"Purged {app_count} applications and {job_count} jobs older than {days} days.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--days", type=int, default=90)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    asyncio.run(purge(args.days, args.dry_run))
