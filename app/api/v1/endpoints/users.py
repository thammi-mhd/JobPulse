from fastapi import APIRouter, Depends, HTTPException, status

from app.api.dependency import get_auth_service, get_current_user, get_user_repository
from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.schemas.user import (
    EmailUpdate,
    PasswordUpdate,
    UsernameUpdate,
    UserEnvelope,
    UserResponse,
    UsersEnvelope,
)
from app.services.auth_service import AuthService

router = APIRouter(prefix="/users", tags=["users"])


def ensure_self_or_admin(current_user: User, user_id: int) -> None:
    if not current_user.is_admin and current_user.id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied",
        )


# Use collection/resource routes rather than action names in the URL.
@router.get("/me", response_model=UserResponse, status_code=status.HTTP_200_OK)
def get_current_user_details(
    current_user: User = Depends(get_current_user),
) -> UserResponse:
    return UserResponse.model_validate(current_user)


@router.get("/", response_model=UsersEnvelope, status_code=status.HTTP_200_OK)
def get_all_users(
    current_user: User = Depends(get_current_user),
    repository: UserRepository = Depends(get_user_repository),
) -> UsersEnvelope:
    if not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied",
        )

    users = repository.users()
    return UsersEnvelope(
        message="Users retrieved successfully" if users else "No users found",
        users=[UserResponse.model_validate(user) for user in users],
    )


@router.get(
    "/{user_id}",
    response_model=UserEnvelope,
    status_code=status.HTTP_200_OK,
)
def get_user(
    user_id: int,
    current_user: User = Depends(get_current_user),
    repository: UserRepository = Depends(get_user_repository),
) -> UserEnvelope:
    ensure_self_or_admin(current_user, user_id)
    user = repository.get_user_by_id(user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    return UserEnvelope(
        message="User retrieved successfully",
        user=UserResponse.model_validate(user),
    )




@router.patch(
    "/{user_id}/username",
    response_model=UserEnvelope,
    status_code=status.HTTP_200_OK,
)
def update_username(
    user_id: int,
    update: UsernameUpdate,
    current_user: User = Depends(get_current_user),
    repository: UserRepository = Depends(get_user_repository),
) -> UserEnvelope:
    ensure_self_or_admin(current_user, user_id)
    user = repository.get_user_by_id(user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    updated_user = repository.update_username(user, update.new_username)
    return UserEnvelope(
        message="Username updated successfully",
        user=UserResponse.model_validate(updated_user),
    )


@router.patch(
    "/{user_id}/email",
    response_model=UserEnvelope,
    status_code=status.HTTP_200_OK,
)
def update_email(
    user_id: int,
    update: EmailUpdate,
    current_user: User = Depends(get_current_user),
    repository: UserRepository = Depends(get_user_repository),
) -> UserEnvelope:
    ensure_self_or_admin(current_user, user_id)
    user = repository.get_user_by_id(user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    new_email = str(update.new_email)
    existing_user = repository.get_user_by_email(new_email)
    if existing_user is not None and existing_user.id != user_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already exists",
        )

    updated_user = repository.update_email(user, new_email)
    return UserEnvelope(
        message="Email updated successfully",
        user=UserResponse.model_validate(updated_user),
    )


@router.patch(
    "/{user_id}/password",
    response_model=UserEnvelope,
    status_code=status.HTTP_200_OK,
)
def update_password(
    user_id: int,
    update: PasswordUpdate,
    current_user: User = Depends(get_current_user),
    repository: UserRepository = Depends(get_user_repository),
    auth_service: AuthService = Depends(get_auth_service),
) -> UserEnvelope:
    ensure_self_or_admin(current_user, user_id)
    user = repository.get_user_by_id(user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    from app.core.security import hash_password, verify_password

    if not verify_password(update.current_password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Old password does not match",
        )
    if not auth_service.verify_otp(
        str(user.email),
        update.otp,
        "password_reset",
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired password reset code",
        )

    updated_user = repository.update_password(
        user,
        hash_password(update.new_password),
    )
    auth_service.auth_repository.revoke_all_for_user(user.id)
    return UserEnvelope(
        message="Password updated successfully",
        user=UserResponse.model_validate(updated_user),
    )


@router.delete(
    "/{user_id}",
    response_model=UserEnvelope,
    status_code=status.HTTP_200_OK,
)
def delete_user(
    user_id: int,
    current_user: User = Depends(get_current_user),
    repository: UserRepository = Depends(get_user_repository),
) -> UserEnvelope:
    ensure_self_or_admin(current_user, user_id)
    user = repository.get_user_by_id(user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    response_user = UserResponse.model_validate(user)
    repository.delete_user(user)
    return UserEnvelope(
        message="User deleted successfully",
        user=response_user,
    )
