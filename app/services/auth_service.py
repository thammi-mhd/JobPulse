
from app.core.exceptions import (
    EmailAlreadyRegisteredError,
    InvalidCredentialsError,
)
from app.core.security import (
    create_access_token,
    hash_password,
    verify_password,
)
from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.repositories.auth_repository import AuthRepository
from app.schemas.auth import UserLogin
from app.schemas.user import UserCreate


class AuthService:
    def __init__(
        self,
        user_repository: UserRepository,
        auth_repository: AuthRepository,
    ):
        self.user_repository = user_repository
        self.auth_repository = auth_repository

    def register(self, user_data: UserCreate) -> User:
        email = str(user_data.email).lower()

        existing_user = self.user_repository.get_user_by_email(email)

        if existing_user:
            raise EmailAlreadyRegisteredError(
                "Email is already registered"
            )

        hashed_password = hash_password(user_data.password)

        return self.user_repository.create_user(
            username=user_data.username,
            email=email,
            hashed_password=hashed_password,
        )

    def login(self, credentials: UserLogin) -> str:
        
        email = str(credentials.email).lower()

        user = self.user_repository.get_user_by_email(email)

        if user is None or not verify_password(
            credentials.password,
            user.hashed_password,
        ):
            raise InvalidCredentialsError(
                "Invalid email or password"
            )

        return create_access_token(
            data={"sub": str(user.id)}
        )

    def login_pair(self, credentials: UserLogin) -> tuple[str, str]:
        access_token = self.login(credentials)
        user = self.user_repository.get_user_by_email(str(credentials.email).lower())
        if user is None:
            raise InvalidCredentialsError("Invalid email or password")
        refresh_token = self.auth_repository.create_refresh_token(user.id)
        return access_token, refresh_token

    def refresh(self, refresh_token: str) -> tuple[str, str] | None:
        result = self.auth_repository.rotate_refresh_token(refresh_token)
        if result is None:
            return None
        user, replacement = result
        access_token = create_access_token(data={"sub": str(user.id)})
        return access_token, replacement

    def request_otp(self, email: str, purpose: str) -> bool:
        user = self.user_repository.get_user_by_email(email.lower())
        if user is None:
            return False
        otp = f"{secrets.randbelow(1_000_000):06d}"
        otp_hash = hash_password(otp)
        self.auth_repository.invalidate_otps(user.id, purpose)
        self.auth_repository.create_otp(user, purpose, otp_hash)
        self._deliver_otp(email, otp, purpose)
        return True

    def verify_otp(self, email: str, otp: str, purpose: str) -> bool:
        user = self.user_repository.get_user_by_email(email.lower())
        if user is None:
            return False
        record = self.auth_repository.latest_otp(user.id, purpose)
        if record is None or record.is_used:
            return False
        if record.expires_at <= datetime.now(timezone.utc):
            record.is_used = True
            self.auth_repository.consume_otp(record)
            return False
        if not verify_password(otp, record.otp_hash):
            self.auth_repository.increment_otp_attempt(record)
            return False
        if purpose == "email_verification":
            self.user_repository.update_verified(user)
        self.auth_repository.consume_otp(record)
        return True

    def reset_password(self, email: str, otp: str, new_password: str) -> bool:
        if not self.verify_otp(email, otp, "password_reset"):
            return False
        user = self.user_repository.get_user_by_email(email.lower())
        if user is None:
            return False
        hashed_password = hash_password(new_password)
        self.user_repository.update_password(
            user,
            hashed_password,
        )
        self.auth_repository.revoke_all_for_user(user.id)
        return True

    @staticmethod
    def _deliver_otp(email: str, otp: str, purpose: str) -> None:
        if not settings.SMTP_HOST:
            raise RuntimeError(
                "SMTP_HOST is not configured; OTP email delivery is unavailable"
            )
        message = EmailMessage()
        message["Subject"] = "Your JobPulse verification code"
        message["From"] = settings.SMTP_FROM
        message["To"] = email
        message.set_content(
            f"Your JobPulse {purpose.replace('_', ' ')} code is {otp}. "
            f"It expires in {settings.OTP_TTL_MINUTES} minutes."
        )
        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=10) as server:
            server.starttls()
            if settings.SMTP_USER and settings.SMTP_PASSWORD:
                server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            server.send_message(message)
import secrets
import smtplib
from email.message import EmailMessage

from datetime import datetime, timezone

from app.core.config import settings
