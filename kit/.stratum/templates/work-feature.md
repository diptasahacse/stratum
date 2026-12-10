---
id: {{id}}
type: work
kind: feature
title: "{{title}}"
status: draft
tier: {{tier}}
version: 1.0.0
owner: {{owner}}
assignee:
priority: {{priority}}
traces: {{traces}}
packet: []
scope:
  - {{path/glob the implementer may change, e.g. services/catalog/**}}
branch: {{branch}}
pr:
summary: "{{one line}}"
---

# {{title}}

<!-- A feature work item. Tier 2+: the packet usually holds new/changed FRs (and an ADR if the
     architecture changes); child tasks trace this item. Tier 0-1: this item is executed directly.
     Skill: stratum-work (feature playbook). -->

## Request

{{request}}

## Goal

{{What will be true for the user when this is done.}}

## Context

- Capability / FRs: {{CAP-xxxx, FR-xxxx (new or changed)}}
- Design constraints: {{ADR/SVC/ARC IDs}}
- Affected services (`stratum owner <path>`): {{SVC-xxxx}}

## Acceptance criteria

1. **Given** {{context}} **when** {{action}} **then** {{observable result}}.

## Test plan

- Unit: {{...}}
- Integration / contract: {{...}}
- NFR checks: {{latency, security, ...}}

## Out of scope

- {{...}}

## Implementation notes

<!-- Filled by the implementer while working. Deviations must be none; otherwise raise a question or CR. -->
