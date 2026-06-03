# Manual Testing Guide

Use this guide to verify the prototype end to end after starting the local Docker Compose stack.

## 1. Start the Stack

```bash
docker compose up --build
```

Expected services:

- API: http://localhost:8000
- API docs: http://localhost:8000/docs
- UI: http://localhost:3000
- PostgreSQL: `localhost:5432`
- Redis: `localhost:6379`

## 2. Health Checks

```bash
curl http://localhost:8000/live
curl http://localhost:8000/ready
curl http://localhost:8000/health
```

Expected:

- `/live` returns `{"status":"ok"}`.
- `/ready` and `/health` show PostgreSQL as `ok`.
- Redis should be `ok` when the Compose Redis service is running.

## 3. Create Documents

Create a document for tenant A:

```bash
curl -X POST http://localhost:8000/documents \
  -H 'Content-Type: application/json' \
  -H 'X-Tenant-Id: tenant-a' \
  -d '{
    "title": "PostgreSQL Search Guide",
    "body": "PostgreSQL full text search supports ranked document retrieval and snippets.",
    "metadata": {"category": "database", "owner": "team-search"}
  }'
```

Create another document for tenant A:

```bash
curl -X POST http://localhost:8000/documents \
  -H 'Content-Type: application/json' \
  -H 'X-Tenant-Id: tenant-a' \
  -d '{
    "title": "FastAPI Service Design",
    "body": "FastAPI powers the document indexing API, tenant checks, rate limits, and health endpoints.",
    "metadata": {"category": "api"}
  }'
```

Create a document for tenant B:

```bash
curl -X POST http://localhost:8000/documents \
  -H 'Content-Type: application/json' \
  -H 'X-Tenant-Id: tenant-b' \
  -d '{
    "title": "Private Tenant B Notes",
    "body": "This tenant B document should not appear in tenant A search results.",
    "metadata": {"category": "isolation"}
  }'
```

Expected:

- Each request returns `201 Created`.
- Each response includes a generated `doc_...` ID.

## 4. Search

Search tenant A:

```bash
curl 'http://localhost:8000/search?q=postgres%20search&tenant=tenant-a'
```

Expected:

- Results only include tenant A documents.
- Response includes `score`, `snippet`, `latency_ms`, and `cached`.

Repeat the same search:

```bash
curl 'http://localhost:8000/search?q=postgres%20search&tenant=tenant-a'
```

Expected:

- The second response should usually show `"cached": true`.

Search tenant B:

```bash
curl 'http://localhost:8000/search?q=tenant&tenant=tenant-b'
```

Expected:

- Tenant B results do not include tenant A documents.

## 5. Tenant Isolation

Take a document ID created under tenant A and try to read it as tenant B:

```bash
curl http://localhost:8000/documents/<tenant-a-document-id> \
  -H 'X-Tenant-Id: tenant-b'
```

Expected:

- API returns `404 Document not found`.
- This confirms document retrieval is tenant-scoped.

## 6. Retrieve Document Details

```bash
curl http://localhost:8000/documents/<document-id> \
  -H 'X-Tenant-Id: tenant-a'
```

Expected:

- API returns full document details including `title`, `body`, `metadata`, `created_at`, and `updated_at`.

## 7. Delete Document

```bash
curl -X DELETE http://localhost:8000/documents/<document-id> \
  -H 'X-Tenant-Id: tenant-a'
```

Expected:

- API returns `204 No Content`.
- Searching again should no longer return the deleted document.
- Tenant search cache should be invalidated after deletion.

## 8. Required Tenant Header

```bash
curl -X POST http://localhost:8000/documents \
  -H 'Content-Type: application/json' \
  -d '{"title": "Missing tenant", "body": "This should fail."}'
```

Expected:

- API returns `400`.
- Response explains that `X-Tenant-Id` is required.

## 9. Optional Tenant API Key Mode

Set `TENANT_API_KEYS` in Docker Compose or the backend environment:

```bash
TENANT_API_KEYS='{"tenant-a":"secret-a"}'
```

Then call:

```bash
curl -X POST http://localhost:8000/documents \
  -H 'Content-Type: application/json' \
  -H 'X-Tenant-Id: tenant-a' \
  -H 'X-API-Key: secret-a' \
  -d '{"title": "Protected tenant", "body": "Authorized request."}'
```

Expected:

- Correct key succeeds.
- Missing or wrong key returns `403`.

## 10. UI Smoke Test

Open http://localhost:3000.

Manual flow:

1. Set tenant to `tenant-a`.
2. Add a document with title, body, and metadata JSON.
3. Search for a term from the document.
4. Select a result and verify the detail panel.
5. Delete the document.
6. Search again and confirm it no longer appears.
7. Change tenant to `tenant-b` and confirm tenant A documents are not visible.

## 11. Rate Limit Check

The default limit is high enough for normal demos. To test quickly, temporarily set:

```text
RATE_LIMIT_REQUESTS=3
RATE_LIMIT_WINDOW_SECONDS=60
```

Restart the backend and run several search requests for the same tenant.

Expected:

- Requests over the limit return `429 Tenant rate limit exceeded`.

## 12. Stop the Stack

```bash
docker compose down
```

Use this when you want to keep the database volume. To remove the database volume too:

```bash
docker compose down -v
```

