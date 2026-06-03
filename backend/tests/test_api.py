from datetime import UTC, datetime

from fastapi.testclient import TestClient

from app.main import app
from app.models.document import Document
from app.schemas.document import DocumentCreate
from app.api import deps
from app.services import documents


client = TestClient(app)


def _doc(tenant_id: str = "tenant-a", document_id: str = "doc_test") -> Document:
    return Document(
        id=document_id,
        tenant_id=tenant_id,
        title="FastAPI PostgreSQL Search",
        body="PostgreSQL full text search supports ranked document retrieval.",
        document_metadata={"category": "engineering"},
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )


def test_create_document_requires_tenant_header() -> None:
    response = client.post("/documents", json={"title": "A", "body": "B"})

    assert response.status_code == 400
    assert response.json()["detail"] == "X-Tenant-Id header is required"


def test_create_document(mocker) -> None:
    created = _doc()
    mocker.patch("app.services.rate_limit.rate_limiter.check")
    mocker.patch("app.services.documents.create_document", return_value=created)

    response = client.post(
        "/documents",
        headers={"X-Tenant-Id": "tenant-a"},
        json={"title": "FastAPI PostgreSQL Search", "body": "Body", "metadata": {"tag": "api"}},
    )

    assert response.status_code == 201
    assert response.json()["tenant_id"] == "tenant-a"


def test_get_document_is_tenant_scoped(mocker) -> None:
    mocker.patch("app.services.rate_limit.rate_limiter.check")
    mock_get = mocker.patch("app.services.documents.get_document", return_value=_doc())

    response = client.get("/documents/doc_test", headers={"X-Tenant-Id": "tenant-a"})

    assert response.status_code == 200
    mock_get.assert_called_once()
    assert mock_get.call_args.args[1] == "tenant-a"


def test_get_document_returns_404(mocker) -> None:
    mocker.patch("app.services.rate_limit.rate_limiter.check")
    mocker.patch("app.services.documents.get_document", return_value=None)

    response = client.get("/documents/missing", headers={"X-Tenant-Id": "tenant-a"})

    assert response.status_code == 404


def test_search_uses_query_tenant(mocker) -> None:
    mocker.patch("app.services.rate_limit.rate_limiter.check")
    mock_search = mocker.patch(
        "app.services.documents.search_documents",
        return_value={
            "query": "postgres",
            "tenant_id": "tenant-a",
            "cached": False,
            "latency_ms": 1,
            "results": [{"id": "doc_1", "title": "Postgres", "snippet": "Postgres", "score": 0.7}],
        },
    )

    response = client.get("/search?q=postgres&tenant=tenant-a")

    assert response.status_code == 200
    assert response.json()["results"][0]["id"] == "doc_1"
    assert mock_search.call_args.args[1] == "tenant-a"


def test_delete_document_returns_204(mocker) -> None:
    mocker.patch("app.services.rate_limit.rate_limiter.check")
    mocker.patch("app.services.documents.delete_document", return_value=True)

    response = client.delete("/documents/doc_1", headers={"X-Tenant-Id": "tenant-a"})

    assert response.status_code == 204


def test_rate_limit_returns_429(mocker) -> None:
    from fastapi import HTTPException

    mocker.patch("app.services.rate_limit.rate_limiter.check", side_effect=HTTPException(429, "Tenant rate limit exceeded"))

    response = client.get("/search?q=postgres&tenant=tenant-a")

    assert response.status_code == 429


def test_authorize_tenant_allows_open_prototype_mode(mocker) -> None:
    mocker.patch("app.api.deps.get_settings", return_value=type("Settings", (), {"tenant_api_keys": {}})())

    assert deps.authorize_tenant("tenant-a", None) == "tenant-a"


def test_authorize_tenant_rejects_wrong_api_key(mocker) -> None:
    mocker.patch(
        "app.api.deps.get_settings",
        return_value=type("Settings", (), {"tenant_api_keys": {"tenant-a": "secret"}})(),
    )

    try:
        deps.authorize_tenant("tenant-a", "wrong")
    except Exception as exc:
        assert getattr(exc, "status_code") == 403
    else:
        raise AssertionError("Expected authorization failure")


def test_search_cache_key_is_tenant_scoped() -> None:
    key_a = documents.cache_service.search_key("tenant-a", "Postgres Search", 10)
    key_b = documents.cache_service.search_key("tenant-b", "Postgres Search", 10)

    assert "tenant-a" in key_a
    assert "tenant-b" in key_b
    assert key_a != key_b
