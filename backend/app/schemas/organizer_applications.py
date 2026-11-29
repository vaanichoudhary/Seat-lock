from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models import ApplicationStatus


class ApplicationCreate(BaseModel):
    full_name: str = Field(min_length=2, max_length=100)
    phone: str = Field(pattern=r"^\+?[0-9][0-9 ()-]{6,18}$")
    organization_name: str = Field(min_length=2, max_length=100)
    city: str = Field(min_length=2, max_length=100)
    website: str | None = Field(default=None, max_length=255, pattern=r"^https?://[^\s/$.?#][^\s]*$")
    about: str = Field(min_length=30, max_length=1000)

    @field_validator("full_name", "phone", "organization_name", "city", "about", mode="before")
    @classmethod
    def strip(cls, v: object) -> object:
        return v.strip() if isinstance(v, str) else v

    @field_validator("website", mode="before")
    @classmethod
    def empty_website_is_none(cls, v: object) -> object:
        if isinstance(v, str):
            return v.strip() or None
        return v


class ApplicationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    full_name: str
    phone: str
    organization_name: str
    city: str
    website: str | None
    about: str
    status: ApplicationStatus
    review_note: str | None
    reviewed_at: datetime | None
    created_at: datetime


class ApplicationAdminOut(ApplicationOut):
    username: str
    email: str


class RejectRequest(BaseModel):
    reason: str = Field(min_length=5, max_length=500)
