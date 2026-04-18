from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from core.database import get_db
from models.schemas import PipelineStartRequest
from tasks.celery_tasks import run_full_pipeline

router = APIRouter(prefix="/pipeline", tags=["Pipeline"])


@router.post("/start", summary="Start the full agent pipeline")
async def start_pipeline(
    request: PipelineStartRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
):
    task = run_full_pipeline.delay(
        search_terms=request.search_terms,
        locations=request.locations,
        min_match_score=request.min_match_score,
        max_jobs=request.max_jobs,
    )
    return {
        "message": "Pipeline started",
        "task_id": task.id,
        "config": request.model_dump(),
    }


@router.get("/status/{task_id}", summary="Check pipeline task status")
async def pipeline_status(task_id: str):
    from tasks.celery_tasks import celery_app
    result = celery_app.AsyncResult(task_id)
    return {
        "task_id": task_id,
        "status": result.status,
        "result": result.result if result.ready() else None,
    }


@router.get("/runs", summary="List recent pipeline runs")
async def list_runs(db: AsyncSession = Depends(get_db)):
    from sqlalchemy import text
    result = await db.execute(
        text("SELECT * FROM pipeline_runs ORDER BY started_at DESC LIMIT 20")
    )
    rows = result.mappings().all()
    return [dict(r) for r in rows]
