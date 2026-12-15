from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field


class ProfileUpdate(BaseModel):
    headline: str | None = Field(default=None, max_length=255)
    summary: str | None = None
    location: str | None = Field(default=None, max_length=255)
    years_experience: int | None = Field(default=None, ge=0, le=80)
    website: str | None = Field(default=None, max_length=500)


class ProfileResponse(ProfileUpdate):
    id: int
    user_id: int
    created_at: datetime
    updated_at: datetime
    model_config = ConfigDict(from_attributes=True)