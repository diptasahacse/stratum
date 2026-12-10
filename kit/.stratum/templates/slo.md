---
id: {{id}}
type: slo
title: "{{title}}"
status: draft
version: 1.0.0
owner: {{owner}}
traces: {{traces}}
objective: {{internal objective as a number, e.g. 99.95}}
sla: {{external contractual commitment, looser than objective, e.g. 99.9 - or remove this line}}
window: {{28d rolling}}
summary: "{{SLI + objective in one line}}"
---

# {{title}}

<!-- SLI = what we measure. SLO = internal target for it. SLA = contract with customers (with penalties),
     always looser than the SLO. Error budget = 1 - SLO. Reference: skill stratum-reliability. -->

## SLI

{{Ratio of good events to valid events, e.g. successful checkout requests (HTTP 2xx/4xx except 429) / all checkout requests, measured at the load balancer.}}

- Good event: {{definition}}
- Valid event: {{definition and exclusions}}
- Data source: {{metrics system, query}}

## Objective

{{e.g. 99.95% of valid requests are good over a rolling 28-day window (≈ 20 min of error budget).}}

| Window | Objective | Error budget |
|--------|-----------|--------------|
| {{28d}} | {{99.95%}} | {{0.05% ≈ 20m 10s}} |

## Error budget policy

<!-- What happens when the budget burns. Agreed with product, so it is a decision, not a guess. -->
- Burn-rate alerts: {{fast burn 14.4x over 1h → page; slow burn 6x over 6h → ticket}}
- When the budget is exhausted: {{feature freeze for the service, reliability work prioritised}}

## SLA

{{External commitment, credits/penalties, exclusions, or "no external SLA".}}

## Dependencies' SLOs

{{Upstream SLOs this SLO relies on. A service cannot be more available than its hard dependencies combined.}}

## Discussion log
