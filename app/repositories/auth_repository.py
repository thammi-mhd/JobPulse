import hashlib
import secrets
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.email_otp import EmailOTP
from app.models.refresh_token import RefreshToken
from app.models.user import User


def _token_hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


class AuthRepository:
    def __init__(self, db: Session):
        self.db = db

    def invalidate_otps(self, user_id: int, purpose: str) -> None:
        statement = select(EmailOTP).where(
            EmailOTP.user_id == user_id,
            EmailOTP.purpose == purpose,
            EmailOTP.is_used == False,
        )
        for otp in self.db.execute(statement).scalars().all():
            otp.is_used = True
        self.db.commit()

    def create_otp(self, user: User, purpose: str, otp_hash: str) -> EmailOTP:
        otp = EmailOTP(
            user_id=user.id,
            otp_hash=otp_hash,
            purpose=purpose,
            expires_at=datetime.now(timezone.utc)
            + timedelta(minutes=settings.OTP_TTL_MINUTES),
        )
        self.db.add(otp)
        self.db.commit()
        self.db.refresh(otp)
        return otp

    def latest_otp(self, user_id: int, purpose: str) -> EmailOTP | None:
        statement = (
            select(EmailOTP)
            .where(
                EmailOTP.user_id == user_id,
                EmailOTP.purpose == purpose,
                EmailOTP.is_used == False,
            )
            .order_by(EmailOTP.created_at.desc())
        )
        return self.db.execute(statement).scalars().first()

    def consume_otp(self, otp: EmailOTP) -> None:
        otp.is_used = True
        self.db.commit()

    def increment_otp_attempt(self, otp: EmailOTP) -> None:
        otp.attempts += 1
        if otp.attempts >= 5:
            otp.is_used = True
        self.db.commit()

    def create_refresh_token(self, user_id: int) -> str:
        token = secrets.token_urlsafe(48)
        refresh = RefreshToken(
            user_id=user_id,
            token_hash=_token_hash(token),
            expires_at=datetime.now(timezone.utc)
            + timedelta(days=settings.REFRESH_TOKEN_TTL_DAYS),
        )
        self.db.add(refresh)
        self.db.commit()
        return token

    def rotate_refresh_token(self, token: str) -> tuple[User, str] | None:
        token_hash = _token_hash(token)
        statement = select(RefreshToken).where(
            RefreshToken.token_hash == token_hash,
            RefreshToken.revoked_at == None,
        )
        refresh = self.db.execute(statement).scalar_one_or_none()
        if refresh is None:
            return None
        if refresh.expires_at <= datetime.now(timezone.utc):
            refresh.revoked_at = datetime.now(timezone.utc)
            self.db.commit()
            return None

        user = self.db.execute(
            select(User).where(User.id == refresh.user_id)
        ).scalar_one_or_none()
        if user is None:
            return None

        replacement = secrets.token_urlsafe(48)
        refresh.revoked_at = datetime.now(timezone.utc)
        refresh.replaced_by_hash = _token_hash(replacement)
        self.db.add(refresh)
        new_refresh = RefreshToken(
            user_id=user.id,
            token_hash=_token_hash(replacement),
            expires_at=datetime.now(timezone.utc)
            + timedelta(days=settings.REFRESH_TOKEN_TTL_DAYS),
        )
        self.db.add(new_refresh)
        self.db.commit()
        return user, replacement

    def revoke_refresh_token(self, token: str) -> bool:
        statement = select(RefreshToken).where(
            RefreshToken.token_hash == _token_hash(token),
        )
        refresh = self.db.execute(statement).scalar_one_or_none()
        if refresh is None or refresh.revoked_at is not None:
            return False
        refresh.revoked_at = datetime.now(timezone.utc)
        self.db.commit()
        return True

    def revoke_all_for_user(self, user_id: int) -> None:
        statement = select(RefreshToken).where(
            RefreshToken.user_id == user_id,
            RefreshToken.revoked_at == None,
        )
        now = datetime.now(timezone.utc)
        for refresh in self.db.execute(statement).scalars().all():
            refresh.revoked_at = now
        self.db.commit()
