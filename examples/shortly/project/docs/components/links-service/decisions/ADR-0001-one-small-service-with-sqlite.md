---
id: ADR-0001
type: adr
title: "One small service with SQLite"
status: approved
version: 1.0.0
owner: dipta
traces: [FR-0001, FR-0002, NFR-0001, NFR-0002]
deciders: [-]
summary: Start with one service and SQLite
runway: [CAP-0002]
proposed_at: 2026-12-11
---

# One small service with SQLite

## Context
FR-0001, FR-0002 and NFR-0001 at fewer than 10,000 links and 50 rps, built by one developer.

## Decision drivers
1. Time to first release (weight 3)  2. Hosting cost (weight 2)  3. Meets NFR-0001 (weight 3)

## Considered options
| Option | Time | Cost | Latency | Score |
|---|---|---|---|---|
| A. One service + SQLite | 3 | 3 | 3 | 24 |
| B. Service + PostgreSQL + Redis cache | 2 | 1 | 3 | 17 |
| C. Serverless + DynamoDB | 1 | 2 | 2 | 13 |

## Decision
Option A, recommended by the architect agent and chosen by dipta.

## Trade-offs
Single node: no horizontal scaling. Acceptable below 500 rps; revisit with a change request above that.

## Consequences
Back up the SQLite file daily. The data model stays portable to PostgreSQL.

## Runway
CAP-0002 (click analytics, horizon later): the redirect path must be able to emit a click event without slowing the
redirect - a later change can add an append-only `clicks` table or a queue. Nothing here blocks it.
