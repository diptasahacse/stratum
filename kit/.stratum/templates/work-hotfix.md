---
id: {{id}}
type: work
kind: hotfix
title: "{{title}}"
status: draft
tier: {{tier}}
version: 1.0.0
owner: {{owner}}
assignee:
severity: {{high|critical}}
traces: {{traces}}
packet: []
postmortem_due: {{postmortem_due}}
scope:
  - {{path/glob of the fix}}
branch: {{branch}}
pr:
summary: "{{one line}}"
---

# {{title}}

<!-- Hotfix lane for a production incident: the smallest safe fix ships first (still approved by a human
     on the PR, still validated), and the full write-up follows. A postmortem (`stratum new analysis "..."
     --kind postmortem --traces {{id}}`) must be approved by `postmortem_due`, or lint fails. -->

## Request

{{request}}

## Incident

{{Start time, detection, impact (users, revenue, data), current mitigation, incident channel/ticket link.}}

## Fix approach

{{Smallest change that stops the impact. What is deliberately left for the follow-up work items.}}

## Acceptance criteria

1. A regression test reproduces the incident and passes after the fix.
2. {{error rate / latency back to normal on dashboard X}}

## Follow-ups

<!-- Work items and CRs created from this incident. -->

## Implementation notes
