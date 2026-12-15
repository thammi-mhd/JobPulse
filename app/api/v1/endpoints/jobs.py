from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.api.dependency import (
    get_current_user,
    get_job_repository,
    get_profile_repository,
)
from app.models.user import User
from app.repositories.job_repository import JobRepository
from app.repositories.profile_repository import ProfileRepository
from app.schemas.job import (
    CompanyCreate,
    CompanyOptionResponse,
    CompanyResponse,
    JobResponse,
    JobSourceCreate,
)

router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.get("/companies", response_model=list[CompanyOptionResponse])
def get_companies(
    current_user: User = Depends(get_current_user),
    repository: JobRepository = Depends(get_job_repository),
):
    return [
        CompanyOptionResponse(
            id=company.id,
            name=company.name,
            website=company.website,
            providers=providers,
            monitorable=bool(providers),
        )
        for company, providers in repository.list_companies()
    ]


@router.get("/recommended", status_code=status.HTTP_200_OK)
def get_recommended_jobs(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    job_repository: JobRepository = Depends(get_job_repository),
    profile_repository: ProfileRepository = Depends(get_profile_repository),
):
    preference = profile_repository.get_preferences(current_user.id)
    if preference is None:
        preference = profile_repository.upsert_preferences(current_user.id, {})
    company_ids = [
        monitor.company_id
        for monitor, _, _ in profile_repository.get_company_monitors(current_user.id)
        if monitor.is_active
    ]
    jobs, total = job_repository.recommend(
        desired_roles=preference.desired_roles,
        locations=preference.locations,
        skills=preference.skills,
        employment_types=preference.employment_types,
        remote_only=preference.remote_only,
        company_ids=company_ids,
        limit=limit,
        offset=offset,
    )
    return {
        "message": "Recommended jobs retrieved successfully",
        "total": total,
        "limit": limit,
        "offset": offset,
        "jobs": [
            JobResponse.model_validate(job).model_dump(mode="json")
            for job in jobs
        ],
    }


@router.get("/saved", status_code=status.HTTP_200_OK)
def get_saved_jobs(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    repository: JobRepository = Depends(get_job_repository),
):
    jobs, total = repository.list_saved_jobs(current_user.id, limit, offset)
    return {
        "message": "Saved jobs retrieved successfully",
        "total": total,
        "limit": limit,
        "offset": offset,
        "jobs": [
            JobResponse.model_validate(job).model_dump(mode="json")
            for job in jobs
        ],
    }


@router.get("", status_code=status.HTTP_200_OK)
def get_jobs(
    q: str | None = Query(default=None, max_length=200),
    location: str | None = Query(default=None, max_length=200),
    employment_type: str | None = Query(default=None, max_length=100),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    repository: JobRepository = Depends(get_job_repository),
):
    jobs, total = repository.search(q, location, employment_type, limit, offset)
    return {
        "message": "Jobs retrieved successfully",
        "total": total,
        "total_jobs": total,
        "limit": limit,
        "offset": offset,
        "jobs": [JobResponse.model_validate(job).model_dump(mode="json") for job in jobs],
    }


@router.get("/{job_id}", response_model=JobResponse)
def get_job(job_id: int, repository: JobRepository = Depends(get_job_repository)):
    job = repository.get_job(job_id)
    if job is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Job not found")
    return JobResponse.model_validate(job)


@router.post("/{job_id}/save", status_code=status.HTTP_201_CREATED)
def save_job(
    job_id: int,
    current_user: User = Depends(get_current_user),
    repository: JobRepository = Depends(get_job_repository),
):
    if repository.get_job(job_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Job not found")
    repository.save_job(current_user.id, job_id)
    return {"message": "Job saved successfully"}


@router.delete("/{job_id}/save")
def unsave_job(
    job_id: int,
    current_user: User = Depends(get_current_user),
    repository: JobRepository = Depends(get_job_repository),
):
    if not repository.unsave_job(current_user.id, job_id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Saved job not found")
    return {"message": "Job removed from saved jobs"}


@router.post("/admin/companies", response_model=CompanyResponse)
def create_company(
    data: CompanyCreate,
    current_user: User = Depends(get_current_user),
    repository: JobRepository = Depends(get_job_repository),
):
    if not current_user.is_admin:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Admin access required")
    company = repository.create_company(data.model_dump(exclude_unset=True))
    return CompanyResponse.model_validate(company)


@router.post("/admin/sources")
def create_source(
    data: JobSourceCreate,
    current_user: User = Depends(get_current_user),
    repository: JobRepository = Depends(get_job_repository),
):
    if not current_user.is_admin:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Admin access required")
    source = repository.create_source(data.model_dump())
    return {"id": source.id, "provider": source.provider, "is_active": source.is_active}


@router.post("/admin/sources/{source_id}/sync")
def sync_source(
    source_id: int,
    current_user: User = Depends(get_current_user),
):
    if not current_user.is_admin:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Admin access required")
    from app.workers.monitoring_tasks import sync_source as sync_task
    sync_task.delay(source_id)
    return {"message": "Job source sync queued", "source_id": source_id}