---
id: {{id}}
type: nfr
category: {{kind}}
title: "{{title}}"
status: draft
version: 1.0.0
owner: {{owner}}
priority: {{priority}}
traces: {{traces}}
summary: "{{metric + target in one line}}"
---

# {{title}}

<!-- An NFR without a number is a wish. Use the scenario form:
     source → stimulus → environment → artefact → response → response measure. -->

## Requirement

{{e.g. Checkout API must stay fast under peak sale traffic.}}

## Quality scenario

| Part | Value |
|------|-------|
| Source | {{who/what}} |
| Stimulus | {{event}} |
| Environment | {{normal / peak / degraded / one AZ down}} |
| Artefact | {{system part}} |
| Response | {{what the system does}} |
| Response measure | {{number}} |

## Measurable target

{{e.g. p99 latency ≤ 300 ms and p50 ≤ 80 ms at 5,000 RPS, measured at the API gateway over 5-minute windows.}}

## Verification

{{How we will prove it: load test, chaos test, security scan, audit, SLO monitoring. Name the tool and the environment.}}

## Scope

{{Which capabilities/services/endpoints it applies to.}}

## Trade-offs accepted

{{What we give up to reach it (cost, consistency, complexity).}}

## Discussion log
