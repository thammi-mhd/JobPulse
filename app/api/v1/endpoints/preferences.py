from fastapi import APIRouter, Depends

from app.api.dependency import get_current_user, get_profile_repository
from app.models.user import User
from app.repositories.profile_repository import ProfileRepository
from app.schemas.preference import (
    CompanyMonitorResponse,
    CompanyWebsiteVerification,
    PreferenceResponse,
    PreferenceUpdate,
)


def make_preference_response(repository: ProfileRepository, user_id: int):
    preference = repository.get_preferences(user_id)
    if preference is None:
        preference = repository.upsert_preferences(user_id, {})
    monitors = []
    for monitor, company, monitorable in repository.get_company_monitors(user_id):
        if not monitor.is_active:
            status = "paused"
        elif monitorable:
            status = "enabled"
        else:
            status = "awaiting_setup"
        monitors.append(
            CompanyMonitorResponse(
                company_id=company.id,
                company_name=company.name,
                company_website=company.website,
                is_active=monitor.is_active,
                monitoring_status=status,
            )
        )
    return PreferenceResponse(
        id=preference.id,
        user_id=preference.user_id,
        desired_roles=preference.desired_roles,
        locations=preference.locations,
        skills=preference.skills,
        employment_types=preference.employment_types,
        minimum_salary=preference.minimum_salary,
        remote_only=preference.remote_only,
        onboarding_completed=preference.onboarding_completed,
        company_monitors=monitors,
    )


router = APIRouter(prefix="/preferences", tags=["preferences"])


@router.post("/verify-company-url")
def verify_company_url(
    request: CompanyWebsiteVerification,
    current_user: User = Depends(get_current_user),
) -> dict:
    return {
        "valid": True,
        "website": str(request.website),
        "message": (
            "HTTPS URL format and host checks passed. The submitted URL was not "
            "requested; automatic monitoring requires a configured supported job source."
        ),
    }


@router.get("", response_model=PreferenceResponse)
def get_preferences(
    current_user: User = Depends(get_current_user),
    repository: ProfileRepository = Depends(get_profile_repository),
) -> PreferenceResponse:
    return make_preference_response(repository, current_user.id)


@router.put("", response_model=PreferenceResponse)
def update_preferences(
    update: PreferenceUpdate,
    current_user: User = Depends(get_current_user),
    repository: ProfileRepository = Depends(get_profile_repository),
) -> PreferenceResponse:
    repository.upsert_preferences(
        current_user.id,
        update.model_dump(exclude={"company_monitors"}),
        [
            {
                **company.model_dump(),
                "company_website": (
                    str(company.company_website)
                    if company.company_website
                    else None
                ),
            }
            for company in update.company_monitors
        ]
        if update.company_monitors is not None
        else None,
    )
    return make_preference_response(repository, current_user.id)