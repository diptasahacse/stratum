---
id: RDY-0001
type: readiness
title: "Shortening and redirects"
status: approved
version: 1.0.0
owner: dipta
traces: [WI-0001]
summary: All decisions made, tests first, nothing open
---

# Shortening and redirects

## Decisions
ADR-0001 (one service + SQLite), Q-0001 (links never expire), FR-0001, FR-0002, NFR-0001, NFR-0002 - all approved.

## Open items
None.

## Assumptions
Under 10,000 links and 50 rps in the first year (VIS-0001, confirmed by dipta).

## Test plan
TPL-0001: four acceptance tests, written first and failing.

## Impact
`stratum impact FR-0001 --what-if`: only WI-0001 and SVC-0001; no other component.

## Sign-off
Ready to build once dipta approves.
