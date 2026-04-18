from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from agents.learning_strategy.agent import LearningStrategyAgent
from core.database import get_db

router = APIRouter(prefix="/strategy", tags=["Strategy"])
_agent = LearningStrategyAgent()


@router.post("/refresh", summary="Re-run the learning strategy agent")
async def refresh_strategy(db: AsyncSession = Depends(get_db)):
    profile_result = await db.execute(
        text("SELECT * FROM candidate_profiles ORDER BY created_at DESC LIMIT 1")
    )
    profile = dict(profile_result.mappings().first() or {})

    apps_result = await db.execute(
        text("SELECT * FROM applications ORDER BY applied_at DESC LIMIT 100")
    )
    applications = [dict(r) for r in apps_result.mappings().all()]

    return await _agent.execute(profile, applications)
