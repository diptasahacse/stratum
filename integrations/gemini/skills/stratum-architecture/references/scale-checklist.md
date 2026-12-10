# Large-scale readiness checklist

Before proposing an architecture for a large-scale product (Facebook/Google/Shopify class), check:

## Load and data
- [ ] Capacity estimate approved for launch, 1 year, 3 years; design holds 3× the next milestone
- [ ] Hot keys and skewed tenants identified (celebrity users, flash sales, big merchants) with mitigation
- [ ] Partitioning keys chosen per large data set; resharding path described
- [ ] Every data set has one owner service and a consistency decision

## Availability and resilience
- [ ] SLO per user-facing capability; dependency SLOs multiply out to the target
- [ ] No single point of failure in the critical path (zone, region, DNS, secrets, CI/CD)
- [ ] Timeouts, retries with jitter, circuit breakers and idempotency on every remote call
- [ ] Graceful degradation: what is switched off first under load (load-shedding order)
- [ ] Multi-AZ by default; multi-region strategy (active-passive / active-active) decided by ADR with RPO/RTO
- [ ] Backups tested by restore; disaster-recovery drill cadence

## Operability
- [ ] Golden signals, tracing and structured logs per service; dashboards and alerts with runbooks
- [ ] Progressive delivery (canary / blue-green), feature flags, automatic rollback criteria
- [ ] Capacity alarms and autoscaling signals defined; quotas and rate limits per tenant
- [ ] On-call ownership per service (owner field, CODEOWNERS)

## Security and compliance
- [ ] Threat model per trust boundary; zero-trust service-to-service auth (mTLS/workload identity)
- [ ] Secrets management and rotation; encryption in transit and at rest; PII field-level protection
- [ ] Supply-chain controls: SBOM, dependency policy (`stratum deps check`), signed builds
- [ ] Data residency and retention requirements mapped to storage locations

## Organisation
- [ ] Service boundaries match team boundaries (Conway's law); ID namespaces per team/domain
- [ ] Contracts versioned; backward compatibility policy; consumer-driven contract tests
- [ ] Cost model per unit (per order, per active user) with budget alerts
