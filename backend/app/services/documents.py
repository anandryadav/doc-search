from time import perf_counter

from sqlalchemy import delete, func, select, text
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.document import Document
from app.schemas.document import DocumentCreate
from app.services.cache import cache_service


def create_document(db: Session, tenant_id: str, payload: DocumentCreate) -> Document:
    document = Document(
        tenant_id=tenant_id,
        title=payload.title,
        body=payload.body,
        document_metadata=payload.metadata,
    )
    db.add(document)
    db.commit()
    db.refresh(document)
    cache_service.invalidate_tenant(tenant_id)
    return document


def get_document(db: Session, tenant_id: str, document_id: str) -> Document | None:
    return db.scalar(
        select(Document).where(Document.id == document_id, Document.tenant_id == tenant_id)
    )


def delete_document(db: Session, tenant_id: str, document_id: str) -> bool:
    result = db.execute(
        delete(Document).where(Document.id == document_id, Document.tenant_id == tenant_id)
    )
    db.commit()
    deleted = bool(result.rowcount)
    if deleted:
        cache_service.invalidate_tenant(tenant_id)
    return deleted


def search_documents(db: Session, tenant_id: str, query: str, limit: int = 10) -> dict:
    started = perf_counter()
    settings = get_settings()
    cache_key = cache_service.search_key(tenant_id, query, limit)
    cached = cache_service.get_json(cache_key)
    if cached is not None:
        cached["cached"] = True
        cached["latency_ms"] = int((perf_counter() - started) * 1000)
        return cached

    ts_query = func.websearch_to_tsquery("english", query)
    vector = func.to_tsvector(
        "english",
        func.coalesce(Document.title, "") + text("' '") + func.coalesce(Document.body, ""),
    )
    snippet = func.ts_headline(
        "english",
        Document.body,
        ts_query,
        "MaxWords=18, MinWords=8, ShortWord=3, HighlightAll=false",
    )
    statement = (
        select(
            Document.id,
            Document.title,
            snippet.label("snippet"),
            func.ts_rank_cd(vector, ts_query).label("score"),
        )
        .where(Document.tenant_id == tenant_id)
        .where(vector.op("@@")(ts_query))
        .order_by(text("score DESC"), Document.created_at.desc())
        .limit(limit)
    )
    rows = db.execute(statement).all()
    response = {
        "query": query,
        "tenant_id": tenant_id,
        "cached": False,
        "latency_ms": int((perf_counter() - started) * 1000),
        "results": [
            {
                "id": row.id,
                "title": row.title,
                "snippet": row.snippet,
                "score": float(row.score or 0),
            }
            for row in rows
        ],
    }
    cache_service.set_json(cache_key, response, settings.search_cache_ttl_seconds)
    return response

