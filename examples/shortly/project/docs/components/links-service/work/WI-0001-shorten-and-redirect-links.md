---
id: WI-0001
type: work
kind: feature
title: "Shorten and redirect links"
status: done
tier: 2
version: 1.0.0
owner: dipta
assignee: implementer-agent
priority: -
traces: [FR-0001, FR-0002]
packet: []
scope: [src/shortly/**, tests/**]
branch: feature/WI-0001-shorten-and-redirect-links
pr:
summary: First version of shortening and redirects
---

# Shorten and redirect links

## Request
ebar link shorten ar redirect er feature ta banai

## Goal
Owners can create short links (FR-0001) and buyers are redirected (FR-0002).

## Context
- FRs: FR-0001, FR-0002  - Design: ADR-0001, SVC-0001  - NFR: NFR-0001

## Acceptance criteria
1. All acceptance criteria of FR-0001 and FR-0002, each with an automated test.

## Test plan
- Unit: `tests/test_app.py` (shorten, reject non-http, unknown code)
- NFR: k6 redirect test (release pipeline)

## Out of scope
- HTTP layer polish, analytics
