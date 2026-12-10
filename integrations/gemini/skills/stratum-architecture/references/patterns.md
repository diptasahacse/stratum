# Pattern catalogue (when to use, when not to)

| Pattern | Use when | Avoid when / cost |
|---------|----------|-------------------|
| Modular monolith | 1-3 teams, product still changing, strong consistency across modules needed | independent scaling/deploy of parts is a hard requirement |
| Microservices | many autonomous teams, very different scaling or release cadences, clear bounded contexts | small team, unclear boundaries: distributed-monolith risk, ops cost |
| Cell-based architecture | blast-radius limits at very large scale, tenant isolation | early stage: heavy routing/ops investment |
| API gateway / BFF | many clients with different needs, cross-cutting auth/rate limiting | single client: an extra hop and component |
| Synchronous request/response | the caller needs the answer now, the call chain is short | long chains: availability multiplies down (0.999³ ≈ 0.997) |
| Async messaging / events | decoupling, absorbing bursts, fan-out, eventual consistency is acceptable | immediate consistency needed; debugging and ordering cost |
| Event sourcing | full audit history, temporal queries, complex domain events | simple CRUD: schema evolution and replay complexity |
| CQRS | read and write shapes differ a lot, heavy read scaling | simple domains: two models to keep in sync |
| Saga + outbox | business transaction spans services | a single service can own the invariant (keep it there) |
| Cache-aside | read-heavy, tolerant of brief staleness | write-heavy or strict freshness: invalidation bugs |
| CDN | static/media content, global users | highly personalised dynamic responses |
| Sharding / partitioning | data or write rate beyond one node | before measuring: resharding and cross-shard queries are costly |
| Read replicas | read-heavy with tolerable replica lag | read-your-writes needed without routing logic |
| Circuit breaker, timeout, retry with jitter, bulkhead | every remote dependency | retries without idempotency cause duplicates |
| Rate limiting / load shedding | protecting shared resources, fairness between tenants | — (always define the limits) |
| Feature flags | decoupling deploy from release, gradual rollout | permanent flags: clean them up (work kind improvement) |
| Strangler fig | replacing a legacy system incrementally | — (preferred over big-bang rewrites) |
| Anti-corruption layer | integrating a legacy or third-party model | — |
