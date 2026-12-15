from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ResumeResponse(BaseModel):
    id: int
    original_filename: str
    content_type: str
    size_bytes: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ResumeEnvelope(BaseModel):
    message: str
    resume: ResumeResponse


class ResumesEnvelope(BaseModel):
    message: str
    resumes: list[ResumeResponse]