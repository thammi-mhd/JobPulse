from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.dependency import get_current_user, get_match_repository, get_resume_repository
from app.core.database import get_db
from app.models.user import User
from app.repositories.match_repository import MatchRepository
from app.repositories.resume_repository import ResumeRepository
from app.schemas.match import MatchResponse
from app.services.matching_service import MatchingService


router = APIRouter(prefix="/matches", tags=["matches"])


@router.post("/generate")
def generate_matches(
    limit: int = Query(default=50, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    resume_repository: ResumeRepository = Depends(get_resume_repository),
) -> dict:
    resume = resume_repository.latest_for_user(current_user.id)
    if resume is None:
        raise HTTPException(400, "Upload a resume before generating matches")
    resume_text = resume.parsed_text or ""
    matches = MatchingService().generate_for_user(
        db,
        current_user.id,
        resume_text,
        limit,
    )
    return {"message": "Matches generated", "total": len(matches)}


@router.get("")
def list_matches(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    repository: MatchRepository = Depends(get_match_repository),
) -> dict:
    matches, total = repository.list_for_user(current_user.id, limit, offset)
    return {
        "message": "Matches retrieved successfully",
        "total": total,
        "matches": [MatchResponse.model_validate(match).model_dump(mode="json") for match in matches],
    }