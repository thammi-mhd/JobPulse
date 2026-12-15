from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.resume import Resume
from sqlalchemy import desc


class ResumeRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(
        self,
        user_id: int,
        original_filename: str,
        stored_filename: str,
        content_type: str,
        size_bytes: int,
    ) -> Resume:
        resume = Resume(
            user_id=user_id,
            original_filename=original_filename,
            stored_filename=stored_filename,
            content_type=content_type,
            size_bytes=size_bytes,
        )
        self.db.add(resume)
        self.db.commit()
        self.db.refresh(resume)
        return resume

    def list_for_user(self, user_id: int) -> list[Resume]:
        statement = (
            select(Resume)
            .where(Resume.user_id == user_id)
            .order_by(Resume.created_at.desc())
        )
        return list(self.db.execute(statement).scalars().all())

    def get_for_user(self, resume_id: int, user_id: int) -> Resume | None:
        statement = select(Resume).where(
            Resume.id == resume_id,
            Resume.user_id == user_id,
        )
        return self.db.execute(statement).scalar_one_or_none()

    def delete(self, resume: Resume) -> None:
        self.db.delete(resume)
        self.db.commit()

    def update_parsed(
        self,
        resume: Resume,
        parsed_text: str,
        extracted_skills: list[str],
    ) -> Resume:
        resume.parsed_text = parsed_text
        resume.extracted_skills = extracted_skills
        self.db.commit()
        self.db.refresh(resume)
        return resume

    def latest_for_user(self, user_id: int) -> Resume | None:
        statement = (
            select(Resume)
            .where(Resume.user_id == user_id)
            .order_by(desc(Resume.created_at))
        )
        return self.db.execute(statement).scalars().first()