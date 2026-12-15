import ipaddress
from typing import Literal
from urllib.parse import urlsplit

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    HttpUrl,
    field_validator,
    model_validator,
)


def validate_company_website(value: HttpUrl | None) -> HttpUrl | None:
    if value is None:
        return None
    parsed = urlsplit(str(value))
    hostname = (parsed.hostname or "").rstrip(".").lower()
    if parsed.scheme != "https":
        raise ValueError("Company websites must use HTTPS")
    if parsed.username or parsed.password:
        raise ValueError("Company website URLs cannot include credentials")
    if parsed.port not in (None, 443):
        raise ValueError("Company website URLs cannot use a custom port")
    if (
        not hostname
        or "." not in hostname
        or hostname == "localhost"
        or hostname.endswith((".localhost", ".local", ".internal"))
    ):
        raise ValueError("Enter a public company website hostname")
    try:
        address = ipaddress.ip_address(hostname)
    except ValueError:
        pass
    else:
        if not address.is_global:
            raise ValueError("Company website URLs cannot target a private IP address")
    return value


class CompanyMonitorInput(BaseModel):
    company_name: str = Field(min_length=1, max_length=150)
    company_website: HttpUrl | None = None
    is_active: bool = True

    @field_validator("company_name")
    @classmethod
    def normalize_company_name(cls, value: str) -> str:
        normalized = " ".join(value.split())
        if not normalized:
            raise ValueError("Company name cannot be blank")
        return normalized

    @field_validator("company_website")
    @classmethod
    def validate_website(cls, value: HttpUrl | None) -> HttpUrl | None:
        return validate_company_website(value)


class CompanyWebsiteVerification(BaseModel):
    website: HttpUrl

    @field_validator("website")
    @classmethod
    def validate_website(cls, value: HttpUrl) -> HttpUrl:
        validated = validate_company_website(value)
        if validated is None:
            raise ValueError("Company website is required")
        return validated


class PreferenceUpdate(BaseModel):
    desired_roles: list[str] = Field(default_factory=list, max_length=50)
    locations: list[str] = Field(default_factory=list, max_length=50)
    skills: list[str] = Field(default_factory=list, max_length=50)
    employment_types: list[str] = Field(default_factory=list, max_length=20)
    minimum_salary: int | None = Field(default=None, ge=0)
    remote_only: bool = False
    company_monitors: list[CompanyMonitorInput] | None = Field(
        default=None,
        max_length=50,
    )

    @model_validator(mode="after")
    def validate_unique_companies(self):
        if self.company_monitors is None:
            return self
        names = [entry.company_name.casefold() for entry in self.company_monitors]
        if len(names) != len(set(names)):
            raise ValueError("A company can only be selected once")
        return self


class CompanyMonitorResponse(BaseModel):
    company_id: int
    company_name: str
    company_website: str | None
    is_active: bool
    monitoring_status: Literal["enabled", "awaiting_setup", "paused"]


class PreferenceResponse(BaseModel):
    id: int
    user_id: int
    desired_roles: list[str]
    locations: list[str]
    skills: list[str]
    employment_types: list[str]
    minimum_salary: int | None
    remote_only: bool
    onboarding_completed: bool
    company_monitors: list[CompanyMonitorResponse]
    model_config = ConfigDict(from_attributes=True)