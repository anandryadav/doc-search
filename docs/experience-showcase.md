# Enterprise Experience Showcase

## Similar Distributed System

I have designed and led cloud-native distributed systems across FinTech and AI platform domains, most recently as a Principal Software Engineer and Engineering Manager. At Firmway, I architected a secure financial data automation and reconciliation platform using Python FastAPI, Django, Java Spring Boot, PostgreSQL, Elasticsearch, AWS, and Apache Airflow. The system supported enterprise-scale financial workflows, large ETL pipelines, API integrations, and real-time reconciliation use cases where reliability, tenant/data isolation, and operational visibility were critical.

In my current role at Particle Execution, I lead backend teams building high-availability, low-latency AI-driven platforms on AWS. This includes production-grade RAG pipelines using LangChain and LangGraph, LLM integrations with OpenAI and Google Gemini, model orchestration, and AI observability patterns. These systems are similar in architectural shape to this document search service: canonical data storage, asynchronous processing, search/retrieval pipelines, caching, observability, and scalable API layers.

## Performance Optimization

At Firmway, I led performance and infrastructure optimization initiatives across backend services, data processing workflows, and AWS infrastructure. By reviewing bottlenecks across application, data, and infrastructure layers, we improved system performance by approximately 55%. The work involved tightening backend service design, improving data access patterns, reviewing infrastructure usage, and standardizing engineering practices through code reviews and architecture reviews.

I also helped reduce operational costs by approximately 75% by rethinking cloud resource usage and platform architecture. The optimization balanced cost, reliability, and delivery speed: we avoided over-provisioning, improved service boundaries, and aligned infrastructure capacity with real production workloads. This experience directly informs the design choices in this search prototype, especially the decision to start with PostgreSQL FTS for the MVP while documenting the production path to OpenSearch, Redis Cluster, async workers, and autoscaling.

## Production Incident

In enterprise financial automation systems, production incidents often have high operational impact because delays or incorrect processing can affect reconciliation timelines and downstream business workflows. In my technical leadership role at Firmway, I was responsible for production architecture decisions across application, infrastructure, and data layers, and helped drive resolution when backend services, integrations, or processing pipelines behaved unexpectedly.

A representative incident pattern involved diagnosing failures in distributed financial data processing where the root cause could sit across API integrations, database queries, background jobs, or cloud infrastructure. My approach was to stabilize the affected workflow first, isolate the failing component through logs and runtime signals, coordinate fixes with the team, and then convert the learning into stronger engineering practices such as better monitoring, safer deployment checks, clearer ownership, and architecture review improvements. Before final submission, this section can be sharpened further with one concrete incident, exact timeline, impact, and postmortem actions.

## Architectural Trade-Off

One important architectural trade-off I have repeatedly handled is deciding when to keep a system simple and when to introduce additional distributed components. For example, in FinTech and AI/RAG platforms, adding Elasticsearch/OpenSearch, Airflow pipelines, vector databases, queues, or multi-service orchestration can improve scale and capability, but it also increases operational complexity, cost, and failure modes.

My preferred approach is to start with the simplest architecture that safely meets current requirements, while keeping the design ready for the next scale point. That same thinking is reflected in this prototype: PostgreSQL full-text search is appropriate for MVP because it keeps the system runnable and easy to evaluate, but the production architecture clearly separates PostgreSQL as the source of truth from OpenSearch/Elasticsearch as the query-serving search tier. This balances delivery speed, cost control, and long-term scalability without pretending the MVP alone is enough for 10M+ documents and 1000+ searches per second.

## AI Tool Usage

I used AI assistance to accelerate drafting, implementation planning, documentation structure, and validation of architectural trade-offs. The final design decisions are grounded in my experience building distributed systems, FinTech platforms, cloud-native services, and production-grade AI/RAG applications.
