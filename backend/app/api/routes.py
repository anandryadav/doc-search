from fastapi import APIRouter, Depends, Header, HTTPException, Query, status
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.deps import authorize_tenant, require_authorized_tenant
from app.db.session import get_db
from app.schemas.document import (
    DocumentCreate,
    DocumentCreatedResponse,
    DocumentResponse,
    HealthResponse,
    SearchResponse,
)
from app.services import documents
from app.services.cache import cache_service
from app.services.rate_limit import rate_limiter

router = APIRouter()


@router.post("/documents", response_model=DocumentCreatedResponse, status_code=status.HTTP_201_CREATED)
def create_document(
    payload: DocumentCreate,
    tenant_id: str = Depends(require_authorized_tenant),
    db: Session = Depends(get_db),
) -> DocumentCreatedResponse:
    rate_limiter.check(tenant_id)
    document = documents.create_document(db, tenant_id, payload)
    return DocumentCreatedResponse(
        id=document.id,
        tenant_id=document.tenant_id,
        title=document.title,
        created_at=document.created_at,
    )


@router.get("/search", response_model=SearchResponse)
def search(
    q: str = Query(min_length=1),
    tenant: str = Query(min_length=1),
    limit: int = Query(default=10, ge=1, le=50),
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
    db: Session = Depends(get_db),
) -> SearchResponse:
    authorize_tenant(tenant, x_api_key)
    rate_limiter.check(tenant)
    return SearchResponse(**documents.search_documents(db, tenant, q, limit))


@router.get("/documents/{document_id}", response_model=DocumentResponse)
def get_document(
    document_id: str,
    tenant_id: str = Depends(require_authorized_tenant),
    db: Session = Depends(get_db),
) -> DocumentResponse:
    rate_limiter.check(tenant_id)
    document = documents.get_document(db, tenant_id, document_id)
    if document is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
    return DocumentResponse(
        id=document.id,
        tenant_id=document.tenant_id,
        title=document.title,
        body=document.body,
        metadata=document.document_metadata,
        created_at=document.created_at,
        updated_at=document.updated_at,
    )


@router.delete("/documents/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(
    document_id: str,
    tenant_id: str = Depends(require_authorized_tenant),
    db: Session = Depends(get_db),
) -> None:
    rate_limiter.check(tenant_id)
    deleted = documents.delete_document(db, tenant_id, document_id)
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")


@router.get("/health", response_model=HealthResponse)
def health(db: Session = Depends(get_db)) -> HealthResponse:
    dependencies = {"postgres": "ok", "redis": "ok" if cache_service.ping() else "degraded"}
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        dependencies["postgres"] = "down"
    status_value = "ok" if dependencies["postgres"] == "ok" else "degraded"
    return HealthResponse(status=status_value, dependencies=dependencies)


@router.get("/live")
def live() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/ready", response_model=HealthResponse)
def ready(db: Session = Depends(get_db)) -> HealthResponse:
    return health(db)
