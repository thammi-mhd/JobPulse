from app.core.database import SessionLocal
from app.repositories.resume_repository import ResumeRepository
from app.services.matching_service import MatchingService
from app.workers.celery_app import celery_app


@celery_app.task(name="app.workers.matching_tasks.generate_matches")
def generate_matches(user_id: int) -> int:
    db = SessionLocal()
    try:
        resume = ResumeRepository(db).latest_for_user(user_id)
        if resume is None:
            return 0
        matches = MatchingService().generate_for_user(
            db,
            user_id,
            resume.parsed_text or "",
            50,
        )
        return len(matches)
    finally:
        db.close()