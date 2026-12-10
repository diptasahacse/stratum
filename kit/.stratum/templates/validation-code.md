---
id: {{id}}
type: validation
kind: code
title: "{{title}}"
status: pending
target: {{target}}
target_hash: {{target_hash}}
validator: {{validator}}
verdict: pending
commit: {{commit}}
date: {{date}}
summary: "Code validation of {{target}}: {{task_title}}"
---

# Code validation: {{target}}

<!-- Done by the VALIDATOR role, never by the implementer, in a fresh context.
     Judge the code against the task, not against your own preferences. Evidence for every line. -->

## Checklist

| # | Check | Result (pass/fail) | Evidence (test name, file:line, command output) |
|---|-------|--------------------|--------------------------------------------------|
| 1 | Every acceptance criterion has a test, and the tests pass | | |
| 2 | Behaviour matches the task exactly: no missing and no extra features | | |
| 3 | `stratum scope <task>` passes (no out-of-scope changes) | | |
| 4 | Interfaces match the contracts (OpenAPI/AsyncAPI/proto diff clean or approved) | | |
| 5 | NFR budgets verified (perf test / benchmark / analysis attached) | | |
| 6 | Errors, timeouts, retries, idempotency handled as specified | | |
| 7 | Security: authz checks, input validation, no secrets/PII in code or logs | | |
| 8 | Observability added as specified (metrics, logs, traces) | | |
| 9 | Architecture rules respected (dependencies, layering, data ownership) | | |
| 10 | Code is readable and maintainable; no dead code, no TODOs without a task | | |

## Kind evidence

<!-- Evidence this kind of work must show (from the work kind's config). Each row needs proof. -->
| # | Required evidence | Result (pass/fail) | Proof |
|---|-------------------|--------------------|-------|
{{evidence_rows}}

## Commands run

```
{{e.g. make test; make contract-test; python3 .stratum/bin/stratum.py scope TASK-xxxx --base origin/main}}
```

## Findings

## Verdict

<!-- pass | fail - and one sentence why. Update frontmatter `verdict` and set `status: final`. -->
