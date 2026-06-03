# Production Architecture

## Overview

This document describes the scalable high-level design for the same document search product when it grows beyond the MVP. The target is:

- 10M+ documents across multiple tenants
- 1000+ concurrent searches per second
- P95 search latency under 500ms
- horizontal scale without sticky state
- strong tenant isolation and production observability

The production architecture keeps the API stateless, moves indexing off the request path, and separates canonical storage from the serving search layer.

## Production HLD

```mermaid
flowchart TB
    Client[Clients / Internal Apps] --> CDN[CDN / WAF]
    CDN --> LB[Load Balancer / API Gateway]
    LB --> Auth[AuthN/AuthZ<br/>OIDC, JWT, Tenant Claims]
    Auth --> API[FastAPI API Fleet<br/>Stateless Pods]

    API --> Rate[Rate Limit + Quota Service]
    Rate --> Redis[(Redis Cluster)]
    API --> Cache[Search Result Cache]
    Cache --> Redis

    API --> Primary[(PostgreSQL Primary<br/>Source of Truth)]
    Primary --> Replicas[(Read Replicas)]

    API --> Queue[Kafka / SQS / RabbitMQ<br/>Indexing Events]
    Queue --> Workers[Indexing Worker Pool]
    Workers --> Search[(OpenSearch / Elasticsearch Cluster)]
    Workers --> DLQ[Dead Letter Queue]

    API --> Search
    API --> Audit[Audit Log / Event Stream]

    API --> Obs[Metrics / Logs / Traces]
    Workers --> Obs
    Search --> Obs
    Redis --> Obs
    Primary --> Obs
```

## Key Decisions

| Area | Decision | Why |
| --- | --- | --- |
| API tier | Stateless FastAPI containers behind a load balancer | Horizontal replicas handle more traffic without shared memory |
| Search tier | OpenSearch or Elasticsearch | Built for relevance ranking, sharding, replication, and query concurrency |
| Source of truth | PostgreSQL primary with replicas and partitioning | Durable transactional storage for canonical document state |
| Indexing | Queue-backed workers | Keeps writes fast and lets indexing scale independently |
| Cache | Redis Cluster | Supports hot-query caching and distributed rate limiting |
| Tenant isolation | JWT/OIDC claims and optional PostgreSQL row-level security | Prevents cross-tenant access at multiple layers |
| Resilience | Multi-AZ services, retries, DLQ, circuit breakers | Protects availability during partial failures |
| Observability | Logs, metrics, traces, SLO alerts | Makes latency, errors, and lag visible quickly |

## Scalable Request Flows

### Indexing

```mermaid
sequenceDiagram
    participant Client
    participant API as API Fleet
    participant DB as PostgreSQL
    participant Queue as Message Queue
    participant Worker as Indexing Workers
    participant Search as Search Cluster
    participant DLQ as Dead Letter Queue

    Client->>API: POST /documents with JWT tenant claim
    API->>API: Authorize tenant and validate payload
    API->>DB: Store canonical document
    API->>Queue: Publish document.index_requested event
    API-->>Client: 202 Accepted or 201 Created
    Queue->>Worker: Deliver indexing event
    Worker->>DB: Load canonical document
    Worker->>Search: Upsert tenant-routed search document
    alt Indexing fails repeatedly
        Worker->>DLQ: Store failed event with reason
    end
```

### Search

```mermaid
sequenceDiagram
    participant Client
    participant API as API Fleet
    participant Auth as AuthZ
    participant Redis as Redis Cluster
    participant Search as Search Cluster
    participant DB as PostgreSQL Replica

    Client->>API: GET /search?q=...
    API->>Auth: Validate JWT tenant claim and permissions
    API->>Redis: Check tenant/query cache key
    alt Cache hit
        Redis-->>API: Cached ranked result IDs/snippets
    else Cache miss
        API->>Search: Tenant-routed full-text query
        Search-->>API: Ranked IDs, snippets, scores
        opt Detail hydration required
            API->>DB: Fetch canonical metadata by tenant + IDs
        end
        API->>Redis: Cache result with TTL
    end
    API-->>Client: Ranked search response
```

## Scale Targets

| Target | Strategy |
| --- | --- |
| 10M+ documents | Partition PostgreSQL, index asynchronously, move search serving to OpenSearch/Elasticsearch |
| 1000+ searches/sec | Autoscale API pods and search replicas, use Redis hot-query cache |
| P95 <500ms | Keep result windows small, monitor shard/query latency, cache hot searches |
| Multi-tenant growth | Per-tenant quotas, tenant-aware routing, noisy-neighbor dashboards |
| Horizontal scale | No in-memory session state, separate API/workers/cache/search services |

## Availability and Failure Modes

- Redis unavailable: bypass cache and rate-limit conservatively.
- Search degraded: return partial or degraded responses and alert on search latency/error rate.
- Indexer lag: track queue depth and oldest event age.
- PostgreSQL failover: use managed failover and a stable endpoint.
- Poison event: retry, then send to DLQ for replay or investigation.

## AWS Deployment Path

Use [AWS CI/CD Plan](cicd-aws.md) for the concrete deployment workflow. The production architecture is compatible with ECS Fargate or EKS, but ECS Fargate is the simplest production starting point.
