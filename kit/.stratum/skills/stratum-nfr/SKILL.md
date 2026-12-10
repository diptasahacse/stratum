---
name: stratum-nfr
description: Define measurable non-functional requirements (performance, scalability, availability, reliability, security, privacy, observability, maintainability, cost, compliance, ...) and do back-of-the-envelope capacity estimation. Use when writing or reviewing NFRs, quality attributes, capacity, traffic, storage or cost targets.
---

# Non-functional requirements and capacity (layer 2)

An NFR without a number, a measurement method and a scope is a wish. Every number comes from the user,
from a persona's usage profile, from measured data, or from an approved analysis. You never invent one.
When the user does not know, propose 2-3 candidate targets with what each costs, and let them choose.

## Capacity estimation first
`stratum new analysis "Capacity estimate" --kind capacity --traces VIS-x,PER-y`.
Follow `references/capacity-estimation.md`: show every formula, for launch, 1 year and 3 years.

## NFR per quality attribute
`stratum new nfr "<title>" --kind <category> --traces <GOAL/CAP ids> --priority ...`

Use the quality-attribute scenario: source → stimulus → environment → artefact → response → **response measure**.
Checklist per category (details in `references/quality-attributes.md`):

| Category | Typical measurable target |
|----------|---------------------------|
| performance | p50/p95/p99 latency at a stated load, throughput |
| scalability | peak QPS / data volume handled with ≤ X% latency increase; scale-out time |
| availability | % of good minutes/requests over a window, per user-facing capability |
| reliability | error rate, durability (e.g. 11 nines), RPO/RTO |
| security | authN/Z model, OWASP ASVS level, encryption, vuln remediation time |
| privacy | data minimisation, retention, subject-rights SLA, residency |
| observability | logs/metrics/traces coverage, alert time-to-detect |
| maintainability | deploy frequency, lead time, test coverage floor, module coupling rules |
| cost | cost per 1k requests / per active user / monthly ceiling |
| compliance | named regulations and audit evidence |

`[nfr] required_categories` in config must each get at least one approved NFR before the analysis gate passes.

## Trade-offs
State what each NFR costs: money, complexity, or consistency. Where two NFRs conflict (e.g. latency
vs strong consistency), raise a decision for the architect (skill `stratum-decision`) instead of choosing.

## Done when
Every required category has an approved NFR with a measurable target and a verification method.
