---
id: TPL-0001
type: test-plan
title: "Shortening and redirects"
status: approved
version: 1.0.0
owner: dipta
traces: [WI-0001]
summary: Four acceptance tests written before the code, plus k6
---

# Shortening and redirects

## Scope
WI-0001: FR-0001 and FR-0002, and the security NFR NFR-0002.

## Acceptance tests
| AC | Test | Fails before code? |
|---|---|---|
| FR-0001 AC1 | `test_shorten_and_resolve` | yes (no module) |
| FR-0001 AC2 / NFR-0002 | `test_rejects_non_http` | yes |
| FR-0002 AC1 | `test_shorten_and_resolve` | yes |
| FR-0002 AC2 | `test_unknown_code_is_none` | yes |

## Scenario coverage
ELC-0001: S1, S2 -> `test_shorten_and_resolve`; S4 -> `test_unknown_code_is_none`; S5 -> `test_rejects_non_http`;
S3 -> follow-up regression test if it appears in practice; S6 -> k6; S7 -> out of scope (later).

## Non-functional tests
NFR-0001: k6, 50 rps for 60 s, p95 < 50 ms, in the release pipeline.

## Test data
Example URLs only; no real shop data.
