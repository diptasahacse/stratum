---
id: NFR-0001
type: nfr
category: performance
title: "Redirect latency"
status: approved
version: 1.0.0
owner: dipta
priority: must
traces: [CAP-0001]
summary: p95 redirect < 50 ms at 50 rps
proposed_at: 2026-12-11
---

# Redirect latency

## Requirement
Redirects must not add noticeable delay on a mobile connection.

## Measurable target
p95 server-side redirect time < 50 ms at 50 requests/second.

## Verification
Load test in CI (k6, 50 rps for 60 s) before each release.
