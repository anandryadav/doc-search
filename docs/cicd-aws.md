# CI/CD Plan for AWS Cloud

## Overview

This project can be deployed to AWS using a container-based CI/CD pipeline. The recommended production path is:

- **GitHub Actions** for CI/CD orchestration
- **Amazon ECR** for backend and frontend container images
- **Amazon ECS Fargate** for API, frontend, and indexing workers
- **Amazon RDS for PostgreSQL** as the source of truth
- **Amazon ElastiCache for Redis** for cache and rate limiting
- **Amazon OpenSearch Service** for production-scale full-text search
- **AWS Secrets Manager / SSM Parameter Store** for secrets and configuration
- **CloudWatch + X-Ray/OpenTelemetry** for logs, metrics, traces, and alarms

ECS Fargate is the recommended first production deployment target because it is simpler than Kubernetes while still supporting horizontal scaling, rolling deployments, health checks, and separate services for API and workers.

## AWS Target Architecture

```mermaid
flowchart TB
    Dev[Developer] --> GitHub[GitHub Repository]
    GitHub --> Actions[GitHub Actions CI/CD]
    Actions --> ECR[Amazon ECR]
    Actions --> Migrate[Migration Job]

    Users[Users] --> CloudFront[CloudFront]
    CloudFront --> WAF[AWS WAF]
    WAF --> ALB[Application Load Balancer]
    ALB --> Frontend[ECS Fargate Frontend]
    ALB --> Backend[ECS Fargate FastAPI]

    Backend --> Redis[ElastiCache Redis]
    Backend --> RDS[RDS PostgreSQL]
    Backend --> SQS[SQS Indexing Queue]
    SQS --> Workers[ECS Fargate Indexing Workers]
    Workers --> RDS
    Workers --> OpenSearch[Amazon OpenSearch]
    Backend --> OpenSearch

    Backend --> CW[CloudWatch Logs/Metrics]
    Workers --> CW
    Frontend --> CW
```

## Environments

Use separate AWS resources per environment:

| Environment | Trigger | Purpose |
| --- | --- | --- |
| `dev` | Push to feature branch or manual workflow | Developer validation and preview testing |
| `staging` | Merge to `main` | Production-like validation, smoke tests, load tests |
| `production` | GitHub release tag or approved manual promotion | Customer-facing deployment |

Each environment should have separate ECR image tags, ECS services, RDS database, Redis cluster, secrets, and OpenSearch domain or isolated indexes.

## CI Pipeline

Run on every pull request:

1. Checkout repository.
2. Install backend dependencies with `uv sync --dev`.
3. Run backend tests with `uv run pytest`.
4. Install frontend dependencies with `npm ci`.
5. Run frontend build with `npm run build`.
6. Validate Docker Compose config with `docker compose config`.
7. Build backend and frontend Docker images.
8. Run dependency/security checks.
9. Publish test/build artifacts if needed.

Required quality gates:

- Backend tests pass.
- Frontend production build passes.
- Docker image builds pass.
- No critical dependency vulnerabilities are introduced.
- Pull request review is approved before merge.

## CD Pipeline

Run on merge to `main` for staging and on release approval for production:

1. Build backend Docker image.
2. Build frontend Docker image.
3. Tag images with Git SHA and environment.
4. Push images to Amazon ECR.
5. Run Alembic migrations as a one-off ECS task.
6. Deploy backend ECS service.
7. Deploy frontend ECS service.
8. Deploy or scale indexing worker ECS service.
9. Run smoke tests against `/ready`, `/health`, and key API endpoints.
10. Monitor CloudWatch alarms during rollout.

Recommended image tag format:

```text
backend:{git_sha}
frontend:{git_sha}
worker:{git_sha}
```

Use immutable image tags for deployments. Avoid deploying `latest` to staging or production.

## Database Migrations

Alembic migrations should run before application rollout:

```bash
uv run alembic upgrade head
```

In AWS, run this as a one-off ECS task using the same backend image and production environment variables.

Migration rules:

- Migrations must be backward-compatible with the currently running application.
- Avoid long table locks on high-traffic tables.
- For large backfills, use separate worker jobs instead of blocking schema migrations.
- Roll forward when possible; rollback plans should be documented for each risky migration.

## Deployment Strategy

Use ECS rolling deployments for the baseline:

- Minimum healthy percent: `100`
- Maximum percent: `200`
- Health check path: `/ready`
- ALB deregistration delay: tuned to active request duration

For stricter production releases, use blue-green deployments with AWS CodeDeploy:

1. Deploy new task set.
2. Run smoke tests against the green target group.
3. Shift a small percentage of traffic.
4. Monitor error rate, latency, and saturation.
5. Complete traffic shift or rollback.

## Rollback Strategy

Rollback should be image-based:

1. Identify last healthy Git SHA.
2. Redeploy previous ECR image tag.
3. Confirm `/ready` and `/health`.
4. Validate key API flows.
5. Review migration compatibility before rolling back code.

If a database migration is not backward-compatible, do not blindly roll back the app. Prefer forward fixes or compatibility migrations.

## Secrets and Configuration

Store secrets outside Git:

- `DATABASE_URL`
- `REDIS_URL`
- `TENANT_API_KEYS`
- JWT/OIDC settings
- OpenSearch credentials
- third-party API keys

Recommended AWS services:

- **Secrets Manager** for credentials and rotated secrets
- **SSM Parameter Store** for non-secret environment configuration
- **KMS** for encryption keys

ECS tasks should receive secrets through task definitions, not baked into images.

## Observability Gates

Deployment should watch these signals:

- API 5xx rate
- API P95/P99 latency
- search P95/P99 latency
- Redis errors and cache hit rate
- RDS CPU, connections, locks, and slow queries
- OpenSearch cluster health and rejected queries
- queue depth and oldest message age
- indexing worker failure rate

Production rollout should pause or rollback if error rate, latency, or saturation crosses defined thresholds.

## Minimal GitHub Actions Sketch

```yaml
name: ci

on:
  pull_request:
  push:
    branches: [main]

jobs:
  test-build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - uses: astral-sh/setup-uv@v5
      - run: uv sync --dev
        working-directory: backend
      - run: uv run pytest
        working-directory: backend

      - uses: actions/setup-node@v4
        with:
          node-version: 22
          cache: npm
          cache-dependency-path: frontend/package-lock.json
      - run: npm ci
        working-directory: frontend
      - run: npm run build
        working-directory: frontend

      - run: docker compose config
```

## Production Promotion Checklist

- CI passed on the exact commit being promoted.
- Backend and frontend images are pushed to ECR with immutable Git SHA tags.
- Alembic migration plan reviewed.
- Smoke tests pass in staging.
- CloudWatch alarms are healthy.
- Rollback image tag is known.
- On-call owner is assigned during production rollout.

