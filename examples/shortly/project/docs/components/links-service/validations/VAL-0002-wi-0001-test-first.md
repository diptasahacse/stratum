---
id: VAL-0002
type: validation
kind: test-first
title: "test-first validation of WI-0001"
status: final
target: WI-0001
target_hash: sha256:b0de1482c0035f7c5d3b
validator: validator-agent
verdict: pass
date: 2026-12-11
summary: "test-first validation of WI-0001: Shorten and redirect links"
---

# Test-first validation: WI-0001

## Checklist

| # | Check | Result | Evidence |
|---|---|---|---|
| 1 | Every AC has a test | pass | TPL-0001 table: 4 of 4 |
| 2 | Tests fail before the code | pass | pytest: 3 errors (shortly.app missing) |

## Verdict

**pass**. Validated in a fresh context by `validator-agent`, who did not write the item or the code.
