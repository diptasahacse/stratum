---
id: {{id}}
type: architecture
kind: data
title: "{{title}}"
status: draft
version: 1.0.0
owner: {{owner}}
traces: {{traces}}
summary: "{{data architecture in one line}}"
---

# {{title}}

<!-- Consistency and availability are chosen per data set, not for the whole system.
     Reference: .stratum/skills/stratum-architecture/references/consistency-and-cap.md -->

## Purpose

{{Which data the system owns, where it lives, how consistent it must be and how it scales.}}

## Data inventory

| Data set | Owner service | Classification (public/internal/PII/PCI) | Volume (from capacity) | Growth | Retention |
|----------|---------------|------------------------------------------|------------------------|--------|-----------|
| {{orders}} | {{SVC-xxxx}} | {{PII}} | {{...}} | {{...}} | {{...}} |

## Consistency matrix

| Data set / operation | Consistency required | Under partition (CAP) | Else (PACELC) | Mechanism | Why |
|----------------------|----------------------|-----------------------|---------------|-----------|-----|
| {{payment capture}} | {{strong / linearizable}} | {{C: reject writes}} | {{L/C: prefer C}} | {{single-leader DB + idempotency key}} | {{money must never double-charge}} |
| {{product view count}} | {{eventual}} | {{A: accept writes}} | {{prefer L}} | {{async counter + periodic merge}} | {{approximate is fine}} |

## Storage choices

| Data set | Store | Model | ADR |
|----------|-------|-------|-----|
| {{...}} | {{PostgreSQL / Cassandra / Redis / S3 / ...}} | {{relational / wide-column / KV / object}} | {{ADR-xxxx}} |

## Partitioning and replication

{{Shard keys, hot-key mitigation, replication factor, leader/follower or multi-leader, read replicas, cross-region strategy.}}

## Cross-service data flows

{{Events, CDC, outbox, sagas, read models (CQRS). How the data stays correct without distributed transactions.}}

## Retention, archival and deletion

{{Legal retention, right-to-erasure path, backups, RPO.}}

## Discussion log
