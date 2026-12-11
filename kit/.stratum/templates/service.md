---
id: {{id}}
type: component
kind: {{kind}}
name: {{name}}
domain: {{domain}}
title: "{{title}}"
status: draft
version: 1.0.0
owner: {{owner}}
traces: {{traces}}
criticality: {{1 (revenue-critical) | 2 | 3}}
code_paths:
  - {{repository paths owned by this service, e.g. services/checkout/**}}
summary: "{{responsibility in one line}}"
---

# {{title}}

<!-- One document per component: a service, web-app, mobile-app, data-pipeline, ml-model, library or
     platform-service (kind). In the scoped layout its folder holds all of the component's documents.
     One document per deployable service (or per module in a modular monolith).
     It must trace to the capability it serves and to the ADR(s) that justify it. -->

## Responsibility

{{Single, clear responsibility. What this service does NOT do.}}

## Owned data

| Data | Store | Consistency (from data view) | Classification |
|------|-------|------------------------------|----------------|
| {{...}} | {{...}} | {{strong/eventual}} | {{PII/...}} |

No other service reads or writes this data directly.

## Interfaces

| Interface | Style | Contract file | Consumers |
|-----------|-------|---------------|-----------|
| {{POST /v1/checkouts}} | {{REST}} | {{contracts/checkout.openapi.yaml}} | {{web, mobile}} |
| {{OrderPlaced}} | {{event}} | {{contracts/order-events.asyncapi.yaml}} | {{fulfilment}} |

Versioning policy: {{semver; backward-compatible changes only within a major version}}.
Idempotency: {{which operations accept an Idempotency-Key and for how long}}.

## Dependencies

| Dependency | Type (sync/async) | Criticality | Timeout / retry / circuit breaker | Fallback |
|------------|-------------------|-------------|-----------------------------------|----------|
| {{payment provider}} | {{sync}} | {{hard}} | {{2s / 2 retries with jitter / open after 50% errors}} | {{queue and confirm later}} |

## Consistency model

{{Within the service: transactions and isolation level. Across services: events, outbox, saga steps and compensations.}}

## Scaling

{{Stateless? Horizontal scaling signal, partitioning key, capacity targets from ANA-xxxx, limits and quotas.}}

## Failure modes

| Failure | Detection | Impact | Mitigation |
|---------|-----------|--------|------------|
| {{DB primary down}} | {{health check}} | {{writes fail}} | {{automatic failover ≤ 30s; writes retried by client}} |

## Observability

{{Golden signals, key business metrics, trace propagation, log fields, dashboards and alerts (each alert → runbook).}}

## SLOs

- {{SLO-xxxx}}

## Discussion log
