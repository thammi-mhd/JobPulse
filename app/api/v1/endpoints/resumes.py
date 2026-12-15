from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from fastapi.responses import FileResponse

from app.api.dependency import get_current_user, get_resume_repository
from app.models.resume import Resume
from app.models.user import User
from app.repositories.resume_repository import ResumeRepository
from app.schemas.resume import ResumeEnvelope, ResumeResponse, ResumesEnvelope
from app.services.resume_service import ResumeService
from app.ml.resume_parser import ResumeParser
from app.ml.skill_extractor import SkillExtractor


router = APIRouter(prefix="/resumes", tags=["resumes"])


@router.post(
    "",
    response_model=ResumeEnvelope,
    status_code=status.HTTP_201_CREATED,
)
async def upload_resume(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    repository: ResumeRepository = Depends(get_resume_repository),
) -> ResumeEnvelope:
    content, original_filename, content_type = await ResumeService.validate_upload(file)
    await file.close()
    extension = Path(original_filename).suffix.lower()
    stored_filename, stored_path = ResumeService.store(content, extension)
    try:
        resume = repository.create(
            user_id=current_user.id,
            original_filename=original_filename,
            stored_filename=stored_filename,
            content_type=content_type,
            size_bytes=len(content),
        )
    except Exception:
        (ResumeService.storage_directory() / stored_filename).unlink(missing_ok=True)
        raise
    try:
        parsed_text = ResumeParser().parse(stored_path)
        extracted_skills = SkillExtractor().extract(parsed_text)
        resume = repository.update_parsed(resume, parsed_text, extracted_skills)
    except Exception:
        resume = repository.update_parsed(resume, "", [])
    return ResumeEnvelope(
        message="Resume uploaded successfully",
        resume=ResumeResponse.model_validate(resume),
    )


@router.get("", response_model=ResumesEnvelope)
def list_resumes(
    current_user: User = Depends(get_current_user),
    repository: ResumeRepository = Depends(get_resume_repository),
) -> ResumesEnvelope:
    resumes = repository.list_for_user(current_user.id)
    return ResumesEnvelope(
        message="Resumes retrieved successfully",
        resumes=[ResumeResponse.model_validate(resume) for resume in resumes],
    )


@router.get("/{resume_id}")
def download_resume(
    resume_id: int,
    current_user: User = Depends(get_current_user),
    repository: ResumeRepository = Depends(get_resume_repository),
) -> FileResponse:
    resume = repository.get_for_user(resume_id, current_user.id)
    if resume is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Resume not found")
    directory = ResumeService.storage_directory()
    path = (directory / resume.stored_filename).resolve()
    if path.parent != directory or not path.is_file():
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Resume file not found")
    return FileResponse(
        path,
        media_type=resume.content_type,
        filename=resume.original_filename,
        headers={"X-Content-Type-Options": "nosniff"},
    )


@router.delete("/{resume_id}", response_model=ResumeEnvelope)
def delete_resume(
    resume_id: int,
    current_user: User = Depends(get_current_user),
    repository: ResumeRepository = Depends(get_resume_repository),
) -> ResumeEnvelope:
    resume = repository.get_for_user(resume_id, current_user.id)
    if resume is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Resume not found")
    response_resume = ResumeResponse.model_validate(resume)
    directory = ResumeService.storage_directory()
    path = (directory / resume.stored_filename).resolve()
    if path.parent == directory:
        path.unlink(missing_ok=True)
    repository.delete(resume)
    return ResumeEnvelope(
        message="Resume deleted successfully",
        resume=response_resume,
    )