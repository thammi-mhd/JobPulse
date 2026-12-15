from datetime import datetime

from pydantic import BaseModel, ConfigDict


class CompanyCreate(BaseModel):
    name: str
    website: str | None = None
    description: str | None = None
    logo_url: str | None = None


class CompanyResponse(CompanyCreate):
    id: int
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)


class CompanyOptionResponse(BaseModel):
    id: int
    name: str
    website: str | None
    providers: list[str]
    monitorable: bool


class JobSourceCreate(BaseModel):
    company_id: int
    provider: str
    board_identifier: str


class JobResponse(BaseModel):
    id: int
    external_id: str
    title: str
    location: str | None
    employment_type: str | None
    description: str
    url: str
    posted_at: datetime | None
    company_id: int
    model_config = ConfigDict(from_attributes=True)