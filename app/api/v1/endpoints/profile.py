from fastapi import APIRouter, Depends

from app.api.dependency import get_current_user, get_profile_repository
from app.models.user import User
from app.repositories.profile_repository import ProfileRepository
from app.schemas.profile import ProfileResponse, ProfileUpdate


router = APIRouter(prefix="/profile", tags=["profile"])


@router.get("", response_model=ProfileResponse)
def get_profile(
    current_user: User = Depends(get_current_user),
    repository: ProfileRepository = Depends(get_profile_repository),
) -> ProfileResponse:
    profile = repository.get_profile(current_user.id)
    if profile is None:
        profile = repository.upsert_profile(current_user.id, {})
    return ProfileResponse.model_validate(profile)


@router.put("", response_model=ProfileResponse)
def update_profile(
    update: ProfileUpdate,
    current_user: User = Depends(get_current_user),
    repository: ProfileRepository = Depends(get_profile_repository),
) -> ProfileResponse:
    profile = repository.upsert_profile(
        current_user.id,
        update.model_dump(exclude_unset=True),
    )
    return ProfileResponse.model_validate(profile)