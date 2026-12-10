---
id: {{id}}
type: validation
kind: spec
title: "{{title}}"
status: pending
target: {{target}}
target_hash: {{target_hash}}
validator: {{validator}}
verdict: pending
date: {{date}}
summary: "Spec validation of {{target}}: {{task_title}}"
---

# Spec validation: {{target}}

<!-- Done by the VALIDATOR role in a fresh context (ideally a different model) BEFORE any code is written.
     Every checklist answer needs evidence (quote the line or ID). Set verdict: pass or fail, status: final. -->

## Checklist

| # | Check | Result (pass/fail) | Evidence |
|---|-------|--------------------|----------|
| 1 | Traces to approved FR/NFR/CR and to approved design (ADR/SVC/ARC) | | |
| 2 | Goal is a single outcome; scope globs are specific and sufficient | | |
| 3 | Every acceptance criterion is testable, unambiguous and has an observable result | | |
| 4 | Acceptance criteria fully cover the referenced FR criteria (nothing silently dropped) | | |
| 5 | Interfaces/data are exact (names, types, status codes, events, migrations) | | |
| 6 | Consistent with ADRs, the service document and contracts (no contradiction) | | |
| 7 | NFR budgets are numeric and have a verification method | | |
| 8 | Error, edge and concurrency cases are specified | | |
| 9 | Security/privacy implications covered (authz, PII, secrets, input validation) | | |
| 10 | No open question blocks it; the Assumptions section is empty | | |
| 11 | Two competent engineers would build materially the same thing from this text | | |
| 12 | Kind-specific inputs are present and real (e.g. reproduction, baseline/target, packages, rollback plan) | | |

## Findings

<!-- Each finding: severity (blocker/major/minor), location, problem, suggested fix. -->

## Verdict

<!-- pass | fail - and one sentence why. Also update the frontmatter `verdict` and set `status: final`. -->
