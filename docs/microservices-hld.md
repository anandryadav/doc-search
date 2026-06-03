# Microservices HLD

## Overview

This HLD decomposes the document search platform into independently deployable services. The MVP keeps these responsibilities inside one FastAPI backend for speed, but production can split them when scale, team ownership, or operational isolation requires it.

Primary goals:

- isolate tenant, document, search, indexing, and operational concerns
- scale search traffic independently from write/indexing traffic
- keep PostgreSQL as the canonical document store
- use events to decouple indexing, audit, analytics, and future integrations
- preserve tenant isolation across every service boundary

## Service Architecture

```mermaid
flowchart TB
    Client[Clients / Next.js UI] --> Gateway[API Gateway / BFF]
    Gateway --> Identity[Identity Service]
    Gateway --> Tenant[Tenant Service]
    Gateway --> Document[Document Service]
    Gateway --> SearchAPI[Search Query Service]

    Document --> DocDB[(Document PostgreSQL)]
    Tenant --> TenantDB[(Tenant Config DB)]
    SearchAPI --> Redis[(Redis Cluster)]
    SearchAPI --> Search[(OpenSearch / Elasticsearch)]

    Document --> EventBus[Event Bus<br/>Kafka / SQS / SNS]
    Tenant --> EventBus
    EventBus --> Indexer[Indexing Service]
    EventBus --> Audit[Audit Service]
    EventBus --> Analytics[Analytics Pipeline]

    Indexer --> DocDB
    Indexer --> Search
    Indexer --> DLQ[Dead Letter Queue]

    Gateway --> Obs[Logs / Metrics / Traces]
    Document --> Obs
    SearchAPI --> Obs
    Indexer --> Obs
    Tenant --> Obs
    Identity --> Obs
```

## Service Responsibilities

| Service | Responsibilities | Owns Data |
| --- | --- | --- |
| API Gateway / BFF | request routing, response shaping, API versioning, coarse rate limiting | no durable business data |
| Identity Service | JWT/OIDC validation, user identity, service-to-service auth | identity provider integration, token metadata |
| Tenant Service | tenant config, quotas, feature flags, API-key fallback, tenant status | tenant records, quotas, plan limits |
| Document Service | create/read/delete documents, canonical metadata, document lifecycle | PostgreSQL document tables |
| Search Query Service | search requests, cache lookup, query validation, relevance options | Redis search cache, no canonical documents |
| Indexing Service | consume document events, transform content, update search index, retry failures | indexing offsets, failure state |
| Audit Service | immutable access and mutation logs | audit event store |
| Analytics Pipeline | usage metrics, search analytics, tenant reporting | analytics warehouse/lake |

## Data Ownership

Each service should own its write model. Other services read through APIs or events instead of writing directly to another service's tables.

| Data | Owner | Store |
| --- | --- | --- |
| document content and metadata | Document Service | PostgreSQL |
| tenant configuration and quotas | Tenant Service | PostgreSQL or DynamoDB |
| search index | Indexing Service | OpenSearch / Elasticsearch |
| search result cache | Search Query Service | Redis Cluster |
| audit trail | Audit Service | append-only log store |
| operational metrics | platform observability | CloudWatch / Prometheus / OpenTelemetry |

## Synchronous APIs

Client-facing synchronous APIs go through the API Gateway / BFF:

- `POST /documents` routes to Document Service.
- `GET /documents/{id}` routes to Document Service.
- `DELETE /documents/{id}` routes to Document Service.
- `GET /search` routes to Search Query Service.
- `GET /health`, `/live`, `/ready` expose service and dependency status.

Service-to-service synchronous calls should be limited to low-latency lookups such as tenant config and authorization. High-volume workflows should use events.

## Event-Driven Workflows

Recommended event types:

```json
{
  "event_id": "evt_123",
  "event_type": "document.index_requested",
  "tenant_id": "tenant-a",
  "document_id": "doc_123",
  "occurred_at": "2026-06-03T10:00:00Z",
  "schema_version": 1
}
```

Core events:

- `document.created`
- `document.updated`
- `document.deleted`
- `document.index_requested`
- `document.indexed`
- `document.index_failed`
- `tenant.quota_updated`
- `tenant.disabled`

Events should include `tenant_id`, `event_id`, `schema_version`, and an idempotency key. Consumers must handle duplicate delivery.

## Create Document Flow

```mermaid
sequenceDiagram
    participant Client
    participant Gateway as API Gateway
    participant Identity
    participant Tenant
    participant Document
    participant DB as Document DB
    participant Bus as Event Bus

    Client->>Gateway: POST /documents
    Gateway->>Identity: Validate JWT
    Gateway->>Tenant: Check tenant status and quota
    Gateway->>Document: Create document
    Document->>DB: Store canonical document
    Document->>Bus: Publish document.created and document.index_requested
    Document-->>Gateway: Created document ID
    Gateway-->>Client: 201 Created
```

## Search Flow

```mermaid
sequenceDiagram
    participant Client
    participant Gateway as API Gateway
    participant Identity
    participant Tenant
    participant SearchAPI as Search Query Service
    participant Redis
    participant Search as Search Cluster

    Client->>Gateway: GET /search?q=...
    Gateway->>Identity: Validate JWT
    Gateway->>Tenant: Check tenant status and quota
    Gateway->>SearchAPI: Search tenant documents
    SearchAPI->>Redis: Check cache
    alt Cache hit
        Redis-->>SearchAPI: Cached results
    else Cache miss
        SearchAPI->>Search: Tenant-routed query
        Search-->>SearchAPI: Ranked results
        SearchAPI->>Redis: Cache response
    end
    SearchAPI-->>Gateway: Search response
    Gateway-->>Client: Ranked results
```

## Indexing Flow

```mermaid
sequenceDiagram
    participant Bus as Event Bus
    participant Indexer as Indexing Service
    participant DB as Document DB
    participant Search as Search Cluster
    participant DLQ as Dead Letter Queue

    Bus->>Indexer: document.index_requested
    Indexer->>DB: Load canonical document by tenant + ID
    Indexer->>Indexer: Normalize and enrich searchable fields
    Indexer->>Search: Upsert or delete search document
    alt Success
        Indexer->>Bus: document.indexed
    else Repeated failure
        Indexer->>DLQ: Failed event with error context
        Indexer->>Bus: document.index_failed
    end
```

## Scaling Model

| Service | Scale Trigger | Scaling Strategy |
| --- | --- | --- |
| API Gateway / BFF | request count, latency | horizontal replicas behind ALB/API Gateway |
| Document Service | write QPS, DB saturation | horizontal replicas, DB connection pooling, PostgreSQL partitioning |
| Search Query Service | search QPS, P95 latency | horizontal replicas, Redis cache, search replicas |
| Indexing Service | queue depth, oldest message age | autoscale workers from event backlog |
| Tenant Service | low QPS, critical dependency | small highly available replica set |
| Audit Service | event throughput | append-only stream and batched writes |

## Reliability

- Use retries with exponential backoff for transient failures.
- Use circuit breakers around Redis, search, and downstream services.
- Use DLQs for events that fail repeatedly.
- Make event consumers idempotent.
- Track queue depth, oldest event age, and indexing failure rate.
- Prefer graceful degradation for cache and analytics failures.

## Security

- Validate JWT/OIDC tokens at the gateway and propagate tenant claims.
- Enforce tenant authorization again inside domain services.
- Use mTLS or signed service-to-service requests for internal traffic.
- Keep secrets in AWS Secrets Manager or SSM Parameter Store.
- Include `tenant_id`, actor, action, and resource ID in audit logs.
- Consider PostgreSQL row-level security for document tables.

## Deployment on AWS

Recommended AWS mapping for a microservices deployment:

| Microservice | AWS Runtime |
| --- | --- |
| API Gateway / BFF | Amazon EKS deployment exposed through AWS Load Balancer Controller or API Gateway |
| Document Service | Amazon EKS deployment with horizontal pod autoscaling |
| Search Query Service | Amazon EKS deployment with horizontal pod autoscaling |
| Indexing Service | Amazon EKS worker deployment autoscaled by queue depth with KEDA |
| Tenant Service | Amazon EKS deployment with multiple replicas |
| Event Bus | SQS/SNS for simpler setup, Kafka/MSK for high-throughput streaming |
| Document DB | Amazon RDS PostgreSQL |
| Search Cluster | Amazon OpenSearch Service |
| Cache | Amazon ElastiCache Redis |
| Observability | CloudWatch Container Insights, X-Ray, OpenTelemetry, Prometheus/Grafana |

EKS is a better fit once the platform has multiple independently owned services because it gives a consistent deployment model for API pods, worker pods, autoscaling policies, service mesh options, Kubernetes-native rollouts, and shared platform controls.

## MVP to Microservices Evolution

Start with the current modular monolith and split only when needed:

1. Extract indexing worker from the FastAPI backend.
2. Move search serving from PostgreSQL FTS to OpenSearch.
3. Split Search Query Service from Document Service.
4. Add Tenant Service for quotas, plans, and tenant lifecycle.
5. Add Audit Service and Analytics Pipeline as event consumers.
6. Introduce API Gateway / BFF once multiple backend services exist.

This keeps the interview MVP realistic while showing a clean production path.
