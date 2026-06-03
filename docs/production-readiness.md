# Production Readiness Analysis

## Scalability

For 100x growth, horizontally scale FastAPI behind a load balancer and move search traffic to OpenSearch or Elasticsearch. Keep PostgreSQL as the source of truth, partition large document tables by tenant or time, add read replicas for non-search reads, and scale indexing workers independently from API traffic.

## Resilience

Add retry policies with exponential backoff for transient database, Redis, and queue failures. Use circuit breakers around optional dependencies such as cache and search. Indexing workers should use dead-letter queues for poison messages and idempotent processing for safe retries.

## Security

Header-based tenant identity is MVP-only. Production should use OIDC/JWT authentication with tenant claims, RBAC/ABAC authorization, audit logs, API gateway protections, request signing where needed, encryption in transit, and encryption at rest. PostgreSQL row-level security can provide defense in depth for tenant isolation.

The implementation now supports a stronger prototype mode through `TENANT_API_KEYS`, where each tenant can require an `X-API-Key` value. This is still not a replacement for OIDC, but it demonstrates that tenant identity and authorization are separate concerns.

## Observability

Emit structured logs with request IDs, tenant IDs, route names, status codes, and latency. Export metrics for request rate, P95/P99 latency, cache hit rate, search latency, indexing lag, queue depth, dependency errors, and rate-limit rejections. Add distributed tracing across API, queue workers, database, cache, and search engine.

## Performance

Monitor query plans and slow queries. Keep full-text indexes healthy, tune PostgreSQL memory settings, and limit result windows. For dedicated search engines, use shard sizing, index lifecycle management, analyzers, and routing strategies aligned to tenant distribution.

## Operations

Deploy with blue-green or rolling releases and run schema migrations separately from application startup. Use readiness checks for dependency availability and liveness checks for container health. Keep configuration in environment variables or a secrets manager.

The backend container runs Alembic migrations before serving traffic in Docker Compose, and application startup schema creation can be disabled with `AUTO_CREATE_TABLES=false`. Production deployments should run migrations as a separate release job before rolling application containers.

## Backup and Recovery

Back up PostgreSQL with point-in-time recovery. Treat search indexes as rebuildable from the source of truth and queue/event log where possible. Test restores regularly and document recovery time objective and recovery point objective.

## SLA Considerations

To target 99.95% availability, run API, cache, database, queue, and search across multiple availability zones. Use autoscaling, load balancing, failover automation, alerting on SLO burn rates, and graceful degradation when Redis or the search index is impaired.

## Cost Optimization

Start with PostgreSQL FTS for smaller tenants and move high-volume tenants to a dedicated search tier when query volume or index size justifies it. Cache hot queries, apply lifecycle policies for old indexes, compress archived documents, and right-size worker fleets based on queue depth.
