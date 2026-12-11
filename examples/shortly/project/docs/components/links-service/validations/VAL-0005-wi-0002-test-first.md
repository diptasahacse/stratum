---
id: VAL-0005
type: validation
kind: test-first
title: "test-first validation of WI-0002"
status: final
target: WI-0002
target_hash: sha256:1c44336404b71e34e0ae
validator: validator-agent
verdict: pass
date: 2026-12-11
summary: "test-first validation of WI-0002: Uppercase short codes return 404"
---

# Test-first validation: WI-0002

## Checklist

| # | Check | Result | Evidence |
|---|---|---|---|
| 1 | Regression test written first | pass | test_uppercase_code_resolves |
| 2 | It fails on main | pass | pytest: 1 failed (resolve('ABCD234') is None) |

## Verdict

**pass**. Validated in a fresh context by `validator-agent`, who did not write the item or the code.
