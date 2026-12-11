---
id: FR-0001
type: requirement
title: "Create a short link"
status: approved
version: 1.0.0
owner: dipta
priority: must
traces: [CAP-0001]
horizon: now
summary: Paste a URL, get a 7-character code
proposed_at: 2026-12-11
---

# Create a short link

## Description
As a shop owner, I want to paste a product URL and get a 7-character short code, so that the link fits in an SMS.

## Acceptance criteria
1. **Given** a valid http(s) URL **when** the owner submits it **then** a 7-character code is returned and stored.
2. **Given** a URL that is not http(s) **when** it is submitted **then** it is rejected with a clear error.

## Business rules
- Codes avoid look-alike characters (l, o, 0, 1) - owners read them aloud on the phone.
- Links never expire (Q-0001).
