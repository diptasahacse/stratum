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
summary: "doc-review validation of {{target}}: {{task_title}}"
---

# Doc review (critic round R2): {{target}}

<!-- Done by the VALIDATOR or CRITIC role in a fresh context, never by the author. Evidence for every line. -->

## Checklist

| # | Check | Result (pass/fail) | Evidence |
|---|-------|--------------------|----------|
| 1 | Every requirement is testable and unambiguous (no vague terms) | | |
| 2 | No two decisions contradict each other | | |
| 3 | Edge cases and failure modes are covered | | |
| 4 | Every open question has options and a recommendation | | |
| 5 | Assumptions are listed and traced | | |

## Findings

## Verdict

<!-- pass | fail. Set `verdict:` in the frontmatter and status: final. -->
