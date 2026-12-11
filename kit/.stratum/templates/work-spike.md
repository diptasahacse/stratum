---
id: {{id}}
type: work
kind: spike
title: "{{title}}"
status: draft
tier: {{tier}}
version: 1.0.0
owner: {{owner}}
assignee:
priority: {{priority}}
traces: {{traces}}
timebox: {{e.g. 2 days}}
scope:
  - {{spikes/<name>/** - throwaway code only}}
branch: {{branch}}
summary: "{{the question this spike answers}}"
---

# {{title}}

<!-- A spike answers a question that cannot be answered by thinking alone. Its output is a decision
     (answer the Q, validate/invalidate the ASM, or write the ADR), never production code. -->

## Request

{{request}}

## Question to answer

{{Q-xxxx / ASM-xxxx and the exact question.}}

## Time box

{{Maximum effort; stop when it is spent, record what is known.}}

## Expected decision

{{Which document gets the answer and what would change it.}}

## Findings

## Acceptance criteria

1. **Given** the time box **when** the spike ends **then** the answer is recorded in {{Q/ASM/ADR}} and traced.
