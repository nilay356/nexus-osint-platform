"""Auth + domain Pydantic schemas (Pydantic v2)."""
from __future__ import annotations

from typing import Any, Optional
from pydantic import BaseModel, Field


class RegisterIn(BaseModel):
    email: str
    password: str = Field(min_length=8, max_length=128)
    full_name: Optional[str] = None


class LoginIn(BaseModel):
    email: str
    password: str


class RefreshIn(BaseModel):
    refresh_token: str


class ApiKeyCreateIn(BaseModel):
    name: str = "default"
    scopes: list[str] = Field(default_factory=lambda: ["read"])
    expires_in_days: Optional[int] = None


class EntityCreateIn(BaseModel):
    type: str = Field(pattern="^(person|domain|ip|organization|social|breach|certificate|other)$")
    name: str = Field(min_length=1, max_length=500)
    description: Optional[str] = None
    risk_score: int = Field(default=0, ge=0, le=100)
    tags: list[str] = Field(default_factory=list)
    meta: dict = Field(default_factory=dict)


class EntityPatchIn(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    risk_score: Optional[int] = Field(default=None, ge=0, le=100)
    tags: Optional[list[str]] = None
    meta: Optional[dict] = None


class ObservationCreateIn(BaseModel):
    source_id: str
    content: str = Field(min_length=1, max_length=10000)
    confidence: int = Field(default=50, ge=0, le=100)
    meta: dict = Field(default_factory=dict)


class RelationshipCreateIn(BaseModel):
    source_id: str
    target_id: str
    relation_type: str = "related"
    strength: int = Field(default=50, ge=0, le=100)
    evidence: Optional[str] = None


class InvestigationCreateIn(BaseModel):
    title: str = Field(min_length=1, max_length=300)
    description: Optional[str] = None
    status: str = Field(default="open", pattern="^(open|closed|archived)$")


class InvestigationPatchIn(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    status: Optional[str] = Field(default=None, pattern="^(open|closed|archived)$")


class NoteIn(BaseModel):
    body: str = Field(min_length=1, max_length=10000)


class WatchlistCreateIn(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    description: Optional[str] = None
    cadence: str = Field(default="daily", pattern="^(hourly|daily|weekly)$")
    enabled: bool = True
    webhook_url: Optional[str] = None


class WatchlistItemIn(BaseModel):
    entity_id: str
    threshold: int = Field(default=0, ge=0, le=100)


class AdvancedSearchIn(BaseModel):
    q: Optional[str] = None
    type: Optional[str] = None
    tags: Optional[list[str]] = None
    min_risk: Optional[int] = Field(default=None, ge=0, le=100)
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)
    sort: Optional[str] = None
