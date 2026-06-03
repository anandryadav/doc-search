# Distributed Document Search Service

Multi-tenant document search MVP built for the Software Engineer technical assessment. The implementation demonstrates document indexing, tenant-scoped retrieval, full-text search with relevance ranking, caching, rate limiting, health checks, and a path to production-scale AWS deployment.

## Stack

- **Backend:** FastAPI, uv, SQLAlchemy, Alembic
- **Frontend:** Next.js, TypeScript
- **Database:** PostgreSQL with full-text search
- **Cache / rate limit:** Redis
- **Local runtime:** Docker Compose
- **Production target:** AWS ECS Fargate, RDS PostgreSQL, ElastiCache Redis, OpenSearch, ECR, CloudWatch

## Repository Layout

```text
backend/                 FastAPI service, uv config, Alembic migrations, tests
frontend/                Next.js tenant-aware search/admin UI
docs/                    Architecture, AWS CI/CD, production-readiness docs
docker-compose.yml       Local multi-service runtime
```

## What It Covers

| Requirement | MVP Implementation | Production Path |
| --- | --- | --- |
| 10M+ documents across tenants | Tenant-scoped PostgreSQL document model | Partitioned PostgreSQL plus OpenSearch indexing |
| Full-text search with ranking | PostgreSQL FTS with ranking and snippets | OpenSearch/Elasticsearch relevance tuning |
| P95 under 500ms | Redis cache and bounded result windows | hot-query cache, search replicas, shard tuning |
| 1000+ concurrent searches/sec | stateless FastAPI API | horizontally scaled API fleet behind load balancer |
| Tenant isolation and security | tenant filters, tenant cache keys, optional API keys | OIDC/JWT tenant claims, RBAC, audit logs, RLS |
| Horizontal scalability | Dockerized stateless services | ECS/EKS services, workers, Redis Cluster, managed search |

## Quickstart

Start the full local stack:

```bash
docker compose up --build
```

Services:

- API: http://localhost:8000
- API docs: http://localhost:8000/docs
- UI: http://localhost:3000
- PostgreSQL: `localhost:5432`
- Redis: `localhost:6379`

Docker must be running before starting the stack.

## Backend Development

```bash
cd backend
uv sync --dev
uv run alembic upgrade head
uv run pytest
uv run uvicorn app.main:app --reload
```

Copy [backend/.env.example](backend/.env.example) to `backend/.env` for local settings outside Docker.

## Frontend Development

```bash
cd frontend
npm ci
npm run build
npm run dev
```

The frontend expects the API at `NEXT_PUBLIC_API_BASE_URL`, defaulting to `http://localhost:8000`.

## Production Controls

- `AUTO_CREATE_TABLES=false` disables startup schema creation; use Alembic migrations.
- `TENANT_API_KEYS='{"tenant-a":"secret"}'` enables prototype tenant API-key enforcement.
- `CORS_ORIGINS='["https://your-ui.example.com"]'` restricts browser origins.
- `WEB_CONCURRENCY=4` controls Gunicorn/Uvicorn workers in the backend container.
- `/live`, `/ready`, and `/health` support container and load-balancer checks.

## API Examples

Create a document:

```bash
curl -X POST http://localhost:8000/documents \
  -H 'Content-Type: application/json' \
  -H 'X-Tenant-Id: tenant-a' \
  -d '{
    "title": "PostgreSQL Search Guide",
    "body": "PostgreSQL full text search supports ranked retrieval across documents.",
    "metadata": {"category": "engineering"}
  }'
```

Search documents:

```bash
curl 'http://localhost:8000/search?q=postgres%20search&tenant=tenant-a'
```

Retrieve a document:

```bash
curl http://localhost:8000/documents/doc_123 \
  -H 'X-Tenant-Id: tenant-a'
```

Delete a document:

```bash
curl -X DELETE http://localhost:8000/documents/doc_123 \
  -H 'X-Tenant-Id: tenant-a'
```

Health check:

```bash
curl http://localhost:8000/health
```

## Verification

Backend tests:

```bash
cd backend
uv run pytest
```

Frontend production build:

```bash
cd frontend
npm run build
```

Docker Compose validation:

```bash
docker compose config
```

Alembic SQL generation:

```bash
cd backend
uv run alembic upgrade head --sql
```

## Documentation

- [Architecture Index](docs/architecture.md)
- [MVP Architecture](docs/mvp-architecture.md)
- [Production Architecture](docs/production-architecture.md)
- [Microservices HLD](docs/microservices-hld.md)
- [AWS CI/CD Plan](docs/cicd-aws.md)
- [Manual Testing Guide](docs/manual-testing.md)
- [Production Readiness](docs/production-readiness.md)
- [Experience Showcase Template](docs/experience-showcase.md)

## Notes

The MVP uses PostgreSQL FTS to keep the prototype runnable and focused. The production architecture moves search serving to OpenSearch or Elasticsearch, keeps PostgreSQL as the source of truth, and uses queue-backed indexing workers for scale and resilience.
