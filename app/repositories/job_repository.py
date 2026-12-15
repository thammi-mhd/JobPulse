from datetime import datetime, timezone

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.models.company import Company
from app.models.job import Job
from app.models.job_source import JobSource
from app.models.saved_job import SavedJob


class JobRepository:
    def __init__(self, db: Session):
        self.db = db

    def create_company(self, data: dict) -> Company:
        existing = self.db.execute(
            select(Company).where(Company.name == data["name"])
        ).scalar_one_or_none()
        if existing:
            return existing
        company = Company(**data)
        self.db.add(company)
        self.db.commit()
        self.db.refresh(company)
        return company

    def create_source(self, data: dict) -> JobSource:
        source = JobSource(**data)
        self.db.add(source)
        self.db.commit()
        self.db.refresh(source)
        return source

    def list_companies(self) -> list[tuple[Company, list[str]]]:
        companies = self.db.execute(
            select(Company).order_by(Company.name)
        ).scalars().all()
        active_sources = self.db.execute(
            select(JobSource.company_id, JobSource.provider)
            .where(JobSource.is_active.is_(True))
            .order_by(JobSource.provider)
        ).all()
        providers_by_company: dict[int, list[str]] = {}
        for company_id, provider in active_sources:
            providers = providers_by_company.setdefault(company_id, [])
            if provider not in providers:
                providers.append(provider)
        return [
            (company, providers_by_company.get(company.id, []))
            for company in companies
        ]

    def search(
        self,
        query: str | None,
        location: str | None,
        employment_type: str | None,
        limit: int,
        offset: int,
    ) -> tuple[list[Job], int]:
        statement = select(Job)
        if query:
            pattern = f"%{query.lower()}%"
            statement = statement.where(Job.title.ilike(pattern) | Job.description.ilike(pattern))
        if location:
            statement = statement.where(Job.location.ilike(f"%{location}%"))
        if employment_type:
            statement = statement.where(Job.employment_type == employment_type)
        total = len(self.db.execute(statement).scalars().all())
        jobs = self.db.execute(
            statement.order_by(Job.posted_at.desc().nullslast(), Job.id.desc())
            .limit(limit)
            .offset(offset)
        ).scalars().all()
        return list(jobs), total

    def recommend(
        self,
        desired_roles: list[str],
        locations: list[str],
        skills: list[str],
        employment_types: list[str],
        remote_only: bool,
        company_ids: list[int],
        limit: int,
        offset: int,
    ) -> tuple[list[Job], int]:
        statement = select(Job)
        roles = [role.strip() for role in desired_roles if role.strip()]
        if roles:
            role_conditions = [
                or_(
                    Job.title.ilike(f"%{role}%"),
                    Job.description.ilike(f"%{role}%"),
                )
                for role in roles
            ]
            statement = statement.where(or_(*role_conditions))

        skill_terms = [skill.strip() for skill in skills if skill.strip()]
        if skill_terms:
            skill_conditions = [
                or_(
                    Job.title.ilike(f"%{skill}%"),
                    Job.description.ilike(f"%{skill}%"),
                )
                for skill in skill_terms
            ]
            statement = statement.where(or_(*skill_conditions))
        location_terms = [
            location.strip()
            for location in locations
            if location.strip()
        ]
        if location_terms:
            statement = statement.where(
                or_(
                    *(
                        Job.location.ilike(f"%{location}%")
                        for location in location_terms
                    )
                )
            )
        if remote_only:
            statement = statement.where(Job.location.ilike("%remote%"))
        types = [
            employment_type.strip()
            for employment_type in employment_types
            if employment_type.strip()
        ]
        if types:
            statement = statement.where(
                or_(*(Job.employment_type.ilike(value) for value in types))
            )
        if company_ids:
            statement = statement.where(Job.company_id.in_(company_ids))

        total = self.db.scalar(
            select(func.count()).select_from(statement.subquery())
        ) or 0
        jobs = self.db.execute(
            statement.order_by(Job.posted_at.desc().nullslast(), Job.id.desc())
            .limit(limit)
            .offset(offset)
        ).scalars().all()
        return list(jobs), total

    def list_saved_jobs(
        self,
        user_id: int,
        limit: int,
        offset: int,
    ) -> tuple[list[Job], int]:
        statement = (
            select(Job)
            .join(SavedJob, SavedJob.job_id == Job.id)
            .where(SavedJob.user_id == user_id)
        )
        total = self.db.scalar(
            select(func.count()).select_from(statement.subquery())
        ) or 0
        jobs = self.db.execute(
            statement.order_by(SavedJob.created_at.desc())
            .limit(limit)
            .offset(offset)
        ).scalars().all()
        return list(jobs), total

    def get_job(self, job_id: int) -> Job | None:
        return self.db.execute(select(Job).where(Job.id == job_id)).scalar_one_or_none()

    def save_job(self, user_id: int, job_id: int) -> SavedJob:
        existing = self.db.execute(
            select(SavedJob).where(
                SavedJob.user_id == user_id,
                SavedJob.job_id == job_id,
            )
        ).scalar_one_or_none()
        if existing:
            return existing
        saved = SavedJob(user_id=user_id, job_id=job_id)
        self.db.add(saved)
        self.db.commit()
        self.db.refresh(saved)
        return saved

    def unsave_job(self, user_id: int, job_id: int) -> bool:
        saved = self.db.execute(
            select(SavedJob).where(
                SavedJob.user_id == user_id,
                SavedJob.job_id == job_id,
            )
        ).scalar_one_or_none()
        if saved is None:
            return False
        self.db.delete(saved)
        self.db.commit()
        return True

    def upsert_source_job(
        self,
        source_id: int,
        company_id: int,
        external_id: str,
        title: str,
        location: str | None,
        employment_type: str | None,
        description: str,
        url: str,
        posted_at: datetime | None,
    ) -> Job:
        job = self.db.execute(
            select(Job).where(
                Job.source_id == source_id,
                Job.external_id == external_id,
            )
        ).scalar_one_or_none()
        if job is None:
            job = Job(
                source_id=source_id,
                company_id=company_id,
                external_id=external_id,
                title=title,
                location=location,
                employment_type=employment_type,
                description=description,
                url=url,
                posted_at=posted_at,
            )
            self.db.add(job)
        else:
            job.title = title
            job.location = location
            job.employment_type = employment_type
            job.description = description
            job.url = url
            job.posted_at = posted_at
        self.db.commit()
        self.db.refresh(job)
        return job

    def get_source(self, source_id: int) -> JobSource | None:
        return self.db.execute(
            select(JobSource).where(JobSource.id == source_id)
        ).scalar_one_or_none()

    def mark_source_synced(self, source: JobSource) -> None:
        source.last_synced_at = datetime.now(timezone.utc)
        self.db.commit()