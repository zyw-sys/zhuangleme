from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class SoftwareOut(BaseModel):
    id: int
    name: str
    slug: str
    display_name: str
    category: str
    source_type: str
    official_url: str
    is_official_download: bool
    description: str
    is_preset: bool
    select_count: int

    class Config:
        from_attributes = True


class VersionOut(BaseModel):
    version: str
    platform: str
    is_stable: bool = True
    is_latest: bool = False
    source: str = "cache"


class ParseRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=500)


class ParseResponse(BaseModel):
    software: SoftwareOut
    detected_name: str
    versions: list[VersionOut]
    default_version: Optional[str] = None
    default_platform: str
    message: str = ""


class GeneratePlanRequest(BaseModel):
    software_id: int
    version: str
    platform: str  # windows / macos / linux
    force: bool = False


class PlanOut(BaseModel):
    id: int
    software_id: int
    software_name: str = ""
    display_name: str = ""
    version: str
    platform: str
    markdown: str
    script_type: str
    script_content: str
    official_link: str
    valid_count: int
    invalid_count: int
    select_count: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class FeedbackCreate(BaseModel):
    rating: str  # valid / invalid
    comment: str = ""
    platform: str = ""


class FeedbackOut(BaseModel):
    id: int
    plan_id: int
    rating: str
    comment: str
    platform: str
    handled: bool
    created_at: datetime
    software_name: str = ""
    version: str = ""
    plan_platform: str = ""

    class Config:
        from_attributes = True


class AdminLogin(BaseModel):
    password: str


class PlanUpdate(BaseModel):
    markdown: str
    script_content: Optional[str] = None
    official_link: Optional[str] = None
    script_type: Optional[str] = None


class StatOut(BaseModel):
    software_name: str
    version: str
    platform: str
    count: int


class HealthOut(BaseModel):
    status: str
    ai_configured: bool
    slogan: str = "今天你装了吗？"
