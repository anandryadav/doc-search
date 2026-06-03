from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class DocumentCreate(BaseModel):
    title: str = Field(min_length=1, max_length=500)
    body: str = Field(min_length=1)
    metadata: dict[str, Any] = Field(default_factory=dict)


class DocumentResponse(BaseModel):
    id: str
    tenant_id: str
    title: str
    body: str
    metadata: dict[str, Any]
    created_at: datetime
    updated_at: datetime


class DocumentCreatedResponse(BaseModel):
    id: str
    tenant_id: str
    title: str
    created_at: datetime


class SearchResult(BaseModel):
    id: str
    title: str
    snippet: str
    score: float


class SearchResponse(BaseModel):
    query: str
    tenant_id: str
    cached: bool
    latency_ms: int
    results: list[SearchResult]


class HealthResponse(BaseModel):
    status: str
    dependencies: dict[str, str]

