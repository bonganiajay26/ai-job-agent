from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from core.database import get_db
from models.schemas import JobResponse

router = APIRouter(prefix="/jobs", tags=["Jobs"])


@router.get("", response_model=List[JobResponse], summary="List discovered jobs")
async def list_jobs(
    platform: Optional[str] = Query(None),
    remote: Optional[bool] = Query(None),
    min_score: float = Query(0.0),
    limit: int = Query(50, le=200),
    offset: int = Query(0),
    db: AsyncSession = Depends(get_db),
):
    filters = ["match_score >= :min_score"]
    params: dict = {"min_score": min_score, "limit": limit, "offset": offset}

    if platform:
        filters.append("platform = :platform")
        params["platform"] = platform
    if remote is not None:
        filters.append("remote = :remote")
        params["remote"] = remote

    where = " AND ".join(filters)
    result = await db.execute(
        text(f"SELECT * FROM jobs WHERE {where} ORDER BY match_score DESC LIMIT :limit OFFSET :offset"),
        params,
    )
    return [dict(r) for r in result.mappings().all()]


@router.get("/{job_id}", summary="Get a single job")
async def get_job(job_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        text("SELECT * FROM jobs WHERE job_id = :job_id"), {"job_id": job_id}
    )
    row = result.mappings().first()
    if not row:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Job not found")
    return dict(row)
