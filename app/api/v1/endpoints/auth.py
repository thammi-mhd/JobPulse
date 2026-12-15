
from fastapi import APIRouter, Depends, HTTPException, Request, status

from app.api.dependency import get_auth_service
from app.core.config import settings
from app.schemas.auth import (
    OTPRequest,
    OTPVerify,
    PasswordReset,
    RefreshRequest,
    Token,
    UserLogin,
)
from app.schemas.user import UserCreate, UserEnvelope, UserResponse
from app.services.auth_service import AuthService
from app.core.redis import enforce_auth_rate_limit


router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserEnvelope, status_code=status.HTTP_201_CREATED,)
def register(user_data: UserCreate, auth_service: AuthService = Depends(get_auth_service),):
    user = auth_service.register(user_data)
    return UserEnvelope(
        message="User registered successfully",
        user=UserResponse.model_validate(user),
    )


@router.post("/login",response_model=Token,status_code=status.HTTP_200_OK,)
async def login(
    request: Request,
    credentials: UserLogin,
    auth_service: AuthService = Depends(get_auth_service),
):
    await enforce_auth_rate_limit(request, str(credentials.email))
    access_token, refresh_token = auth_service.login_pair(credentials)
    return Token(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )


@router.post("/refresh", response_model=Token)
def refresh(
    request: RefreshRequest,
    auth_service: AuthService = Depends(get_auth_service),
) -> Token:
    result = auth_service.refresh(request.refresh_token)
    if result is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Refresh token is invalid or revoked")
    access_token, refresh_token = result
    return Token(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )


@router.post("/logout")
def logout(
    request: RefreshRequest,
    auth_service: AuthService = Depends(get_auth_service),
) -> dict:
    auth_service.auth_repository.revoke_refresh_token(request.refresh_token)
    return {"message": "Logged out successfully"}


@router.post("/otp/request")
def request_otp(
    request: OTPRequest,
    auth_service: AuthService = Depends(get_auth_service),
) -> dict:
    try:
        auth_service.request_otp(str(request.email), "email_verification")
    except RuntimeError as exc:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, str(exc))
    return {"message": "If the account exists, a verification code was sent"}


@router.post("/otp/verify")
def verify_otp(
    request: OTPVerify,
    auth_service: AuthService = Depends(get_auth_service),
) -> dict:
    verified = auth_service.verify_otp(
        str(request.email),
        request.otp,
        "email_verification",
    )
    if not verified:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Invalid or expired verification code")
    return {"message": "Email verified successfully"}


@router.post("/forgot-password")
def forgot_password(
    request: OTPRequest,
    auth_service: AuthService = Depends(get_auth_service),
) -> dict:
    try:
        auth_service.request_otp(str(request.email), "password_reset")
    except RuntimeError as exc:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, str(exc))
    return {"message": "If the account exists, a password reset code was sent"}


@router.post("/reset-password")
def reset_password(
    request: PasswordReset,
    auth_service: AuthService = Depends(get_auth_service),
) -> dict:
    reset = auth_service.reset_password(
        str(request.email),
        request.otp,
        request.new_password,
    )
    if not reset:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Invalid or expired reset code")
    return {"message": "Password reset successfully"}
