from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from agents.resume_analysis.agent import ResumeAnalysisAgent
from core.config import settings
from core.database import get_db

router = APIRouter(prefix="/resume", tags=["Resume"])

_agent = ResumeAnalysisAgent()


@router.post("/upload", summary="Upload and parse a resume")
async def upload_resume(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
):
    if file.content_type not in ("application/pdf", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"):
        raise HTTPException(status_code=400, detail="Only PDF and DOCX files are supported")

    upload_dir = Path(settings.UPLOAD_DIR)
    upload_dir.mkdir(parents=True, exist_ok=True)
    save_path = upload_dir / file.filename

    with open(save_path, "wb") as f:
        content = await file.read()
        f.write(content)

    profile = await _agent.execute(str(save_path))
    return {"message": "Resume parsed successfully", "profile": profile}


@router.get("/profile", summary="Get the parsed candidate profile")
async def get_profile(db: AsyncSession = Depends(get_db)):
    from sqlalchemy import text
    result = await db.execute(text("SELECT * FROM candidate_profiles ORDER BY created_at DESC LIMIT 1"))
    row = result.mappings().first()
    if not row:
        raise HTTPException(status_code=404, detail="No resume uploaded yet")
    return dict(row)
