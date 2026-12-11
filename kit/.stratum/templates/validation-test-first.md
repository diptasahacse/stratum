---
id: {{id}}
type: validation
kind: {{validation_kind}}
title: "{{title}}"
status: pending
target: {{target}}
target_hash: {{target_hash}}
validator: {{validator}}
verdict: pending
date: {{date}}
summary: "test-first validation of {{target}}: {{task_title}}"
---

# Test-first check (round R4): {{target}}

<!-- Done by the VALIDATOR or CRITIC role in a fresh context, never by the author. Evidence for every line. -->

## Checklist

| # | Check | Result (pass/fail) | Evidence |
|---|-------|--------------------|----------|
| 1 | Every acceptance criterion has a test | | |
| 2 | The tests run and FAIL before implementation (red) | | |
| 3 | Tests assert behaviour from the spec, not implementation details | | |
| 4 | Scenario coverage matches the test plan | | |

## Findings

## Verdict

<!-- pass | fail. Set `verdict:` in the frontmatter and status: final. -->
