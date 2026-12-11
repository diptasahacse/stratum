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
summary: "walkthrough validation of {{target}}: {{task_title}}"
---

# Scenario walkthrough (round R3): {{target}}

<!-- Done by the VALIDATOR or CRITIC role in a fresh context, never by the author. Evidence for every line. -->

## Checklist

| # | Check | Result (pass/fail) | Evidence |
|---|-------|--------------------|----------|
| 1 | Every elicitation scenario is answered by an approved FR/ADR/UX flow | | |
| 2 | Failure and abuse scenarios have a defined behaviour | | |
| 3 | Later-horizon scenarios are not blocked by today's design (runway) | | |
| 4 | Cross-component flows have contracts | | |

## Findings

## Verdict

<!-- pass | fail. Set `verdict:` in the frontmatter and status: final. -->
