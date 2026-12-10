---
id: {{id}}
type: work
kind: bugfix
title: "{{title}}"
status: draft
tier: {{tier}}
version: 1.0.0
owner: {{owner}}
assignee:
severity: {{low|medium|high|critical}}
traces: {{traces}}
packet: []
scope:
  - {{path/glob of the fix}}
branch: {{branch}}
pr:
summary: "{{one line}}"
---

# {{title}}

<!-- Bugfix playbook (skill stratum-work): reproduce first, find the root cause, fix the cause (not the symptom),
     prove it with a regression test that fails before and passes after. If the expected behaviour is not specified
     anywhere, that is a spec gap: raise a question or a change to the FR instead of guessing. -->

## Request

{{request}}

## Reproduction

1. {{environment, data, exact steps}}
2. Expected (per {{FR-xxxx / documented behaviour}}): {{...}}
3. Actual: {{error message, status code, log line, screenshot link}}

Failing test that reproduces it: `{{path::test_name}}`

## Root cause

{{Why it happens: the faulty assumption/code path, with file:line. "5 whys" if useful.}}

## Fix approach

{{The smallest change that fixes the cause. Blast radius: what else uses this code?}}

## Acceptance criteria

1. The reproduction test passes; it failed before the fix.
2. {{no regression in ... ; error rate back below ...}}

## Implementation notes
