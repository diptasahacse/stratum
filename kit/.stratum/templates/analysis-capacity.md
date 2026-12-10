---
id: {{id}}
type: analysis
kind: capacity
title: "{{title}}"
status: draft
version: 1.0.0
owner: {{owner}}
traces: {{traces}}
summary: "{{peak QPS / storage / bandwidth in one line}}"
---

# {{title}}

<!-- Back-of-the-envelope estimation (skill: stratum-nfr, reference capacity-estimation.md).
     Every input comes from the human, a persona's usage profile or measured data. Never invent one.
     Show every formula so a reviewer can recompute it. -->

## Question

{{How much traffic, storage and bandwidth must the system handle at launch, at 1 year and at 3 years?}}

## Inputs

| Input | Launch | 1 year | 3 years | Source |
|-------|--------|--------|---------|--------|
| Monthly active users (MAU) | {{}} | {{}} | {{}} | {{VIS/PER/Q id}} |
| Daily active users (DAU) | {{}} | {{}} | {{}} | |
| Actions per DAU per day (read / write) | {{}} | {{}} | {{}} | |
| Peak-to-average ratio | {{}} | {{}} | {{}} | |
| Average object size (bytes) | {{}} | {{}} | {{}} | |
| Retention period | {{}} | {{}} | {{}} | |
| Replication factor | {{}} | {{}} | {{}} | |

## Estimates

| Quantity | Formula | Launch | 1 year | 3 years |
|----------|---------|--------|--------|---------|
| Average write QPS | DAU x writes/day / 86,400 | | | |
| Peak write QPS | avg x peak ratio | | | |
| Average read QPS | DAU x reads/day / 86,400 | | | |
| Peak read QPS | avg x peak ratio | | | |
| Storage growth / day | writes/day x object size | | | |
| Total storage | growth x retention x replication | | | |
| Egress bandwidth | read QPS x response size | | | |
| Cache size (hot 20%) | 0.2 x daily read volume | | | |

## Findings

{{What the numbers imply: single DB vs sharding, need for CDN, cache tier, queue, multi-region.}}

## Recommendation

{{Capacity targets to encode as NFRs (scalability, performance, cost), with headroom policy.}}

## Open questions

## Discussion log
