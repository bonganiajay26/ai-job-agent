from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from agents.tracking_analytics.agent import TrackingAnalyticsAgent
from core.database import get_db
from models.schemas import ApplicationResponse, ApplicationStatus, ApplicationUpdateRequest

router = APIRouter(prefix="/applications", tags=["Applications"])
_tracker = TrackingAnalyticsAgent()


@router.get("", response_model=List[ApplicationResponse], summary="List all applications")
async def list_applications(
    status: Optional[ApplicationStatus] = Query(None),
    limit: int = Query(50, le=200),
    offset: int = Query(0),
    db: AsyncSession = Depends(get_db),
):
    params: dict = {"limit": limit, "offset": offset}
    where = "1=1"
    if status:
        where += " AND status = :status"
        params["status"] = status.value

    result = await db.execute(
        text(f"SELECT * FROM applications WHERE {where} ORDER BY applied_at DESC LIMIT :limit OFFSET :offset"),
        params,
    )
    return [dict(r) for r in result.mappings().all()]


@router.patch("/{job_id}/status", summary="Update application status")
async def update_status(
    job_id: str,
    body: ApplicationUpdateRequest,
    db: AsyncSession = Depends(get_db),
):
    await _tracker.update_status(db, job_id, body.status.value)
    if body.notes:
        await db.execute(
            text("UPDATE applications SET notes = :notes WHERE job_id = :job_id"),
            {"notes": body.notes, "job_id": job_id},
        )
        await db.commit()
    return {"message": f"Status updated to {body.status.value}"}


@router.get("/analytics/summary", summary="Application KPI dashboard")
async def analytics_summary(db: AsyncSession = Depends(get_db)):
    return await _tracker.execute(db)
