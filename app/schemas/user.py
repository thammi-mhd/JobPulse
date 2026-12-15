from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class UserCreate(BaseModel):
    username: str = Field(..., min_length=1, max_length=50, description="The username of the user")
    email: EmailStr = Field(..., description="The email address of the user")
    password: str = Field(..., min_length=8, description="The password for the user")


class UsernameUpdate(BaseModel):
    new_username: str = Field(..., min_length=1, max_length=50)


class EmailUpdate(BaseModel):
    new_email: EmailStr


class PasswordUpdate(BaseModel):
    current_password: str = Field(..., min_length=8)
    new_password: str = Field(..., min_length=8)
    otp: str = Field(..., min_length=6, max_length=6, pattern=r"^\d{6}$")


class UserResponse(BaseModel):
    id: int
    username: str
    email: EmailStr
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# These envelopes keep every endpoint's documented response aligned with its payload.
class UserEnvelope(BaseModel):
    message: str
    user: UserResponse


class UsersEnvelope(BaseModel):
    message: str
    users: list[UserResponse]