from app.core.database import SessionLocal
from app.ml.resume_parser import ResumeParser
from app.ml.skill_extractor import SkillExtractor
from app.repositories.resume_repository import ResumeRepository
from app.workers.celery_app import celery_app


@celery_app.task(name="app.workers.resume_tasks.parse_resume")
def parse_resume(resume_id: int) -> bool:
    db = SessionLocal()
    try:
        from app.models.resume import Resume
        from sqlalchemy import select
        resume = db.execute(
            select(Resume).where(Resume.id == resume_id)
        ).scalar_one_or_none()
        if resume is None:
            return False
        from app.core.config import settings
        from pathlib import Path
        path = (Path(settings.RESUME_STORAGE_DIR) / resume.stored_filename).resolve()
        text = ResumeParser().parse(path)
        ResumeRepository(db).update_parsed(
            resume,
            text,
            SkillExtractor().extract(text),
        )
        return True
    finally:
        db.close()