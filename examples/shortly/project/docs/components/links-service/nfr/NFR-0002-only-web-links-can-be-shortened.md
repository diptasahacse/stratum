---
id: NFR-0002
type: nfr
category: security
title: "Only web links can be shortened"
status: approved
version: 1.0.0
owner: dipta
priority: must
traces: [CAP-0001]
summary: Reject non-http(s) URLs
proposed_at: 2026-12-11
---

# Only web links can be shortened

## Requirement
Short links must never redirect to scripts or local files (no `javascript:`, `data:`, `file:` URLs).

## Measurable target
100% of non-http(s) URLs rejected; covered by an automated test.

## Verification
Unit test `test_rejects_non_http` in CI on every pull request.
