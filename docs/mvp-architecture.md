# MVP Architecture

## Overview

This is the interview prototype for a multi-tenant document search service. It is intentionally small, easy to run locally, and focused on the required behaviors:

- document indexing
- tenant-scoped retrieval and deletion
- full-text search with ranking
- search caching
- per-tenant rate limiting
- health checks

The MVP stack is:

- FastAPI for the API
- Next.js for the demo UI
- PostgreSQL for storage and full-text search
- Redis for cache and rate limits
- Docker Compose for local orchestration

## MVP Architecture

```mermaid
flowchart LR
    User[User] --> UI[Next.js UI]
    UI --> API[FastAPI API]
    API --> Limiter[Per-Tenant Rate Limiter]
    Limiter --> Redis[(Redis)]
    API --> Cache[Search Cache]
    Cache --> Redis
    API --> Postgres[(PostgreSQL)]
    API --> Health[Health Checks]
    Health --> Redis
    Health --> Postgres
```

## Request Flows

### Indexing

```mermaid
sequenceDiagram
    participant Client
    participant API as FastAPI
    participant DB as PostgreSQL
    participant Cache as Redis

    Client->>API: POST /documents with X-Tenant-Id
    API->>API: Validate payload and rate limit tenant
    API->>DB: Insert document
    DB->>DB: Build searchable text for FTS
    API->>Cache: Invalidate tenant search version
    API-->>Client: 201 Created
```

### Search

```mermaid
sequenceDiagram
    participant Client
    participant API as FastAPI
    participant Cache as Redis
    participant DB as PostgreSQL

    Client->>API: GET /search?q=...&tenant=...
    API->>API: Rate limit tenant
    API->>Cache: Lookup tenant/query cache key
    alt Cache hit
        Cache-->>API: Cached results
    else Cache miss
        API->>DB: Query tenant-scoped FTS index
        DB-->>API: Ranked results and snippets
        API->>Cache: Store response with TTL
    end
    API-->>Client: Search response
```

## Storage Strategy

PostgreSQL is the source of truth and the search engine for the MVP.

- `to_tsvector` builds searchable content from title and body.
- `websearch_to_tsquery` supports user-friendly search syntax.
- `ts_rank_cd` ranks results.
- `ts_headline` returns snippets.
- a GIN expression index keeps search fast enough for the prototype.

This keeps setup simple and shows the core architecture without adding extra moving parts.

## Multi-Tenancy

Tenant isolation is logical in the MVP:

- `X-Tenant-Id` is required for document create, retrieve, and delete.
- `tenant` query parameter is required for search.
- all document queries filter by `tenant_id`.
- Redis cache keys include tenant ID.
- rate limits are tracked per tenant.

This is enough for the interview prototype, while the production doc shows how to evolve to JWT/OIDC and PostgreSQL row-level security.

## What This MVP Demonstrates

| Requirement | Covered By |
| --- | --- |
| Tenant isolation | Header/query tenant scoping and per-tenant cache/rate limits |
| Search ranking | PostgreSQL FTS with relevance scoring |
| Low latency behavior | Redis caching and bounded result size |
| Operational sanity | Health endpoints and Docker Compose deployment |

