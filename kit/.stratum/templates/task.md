---
id: {{id}}
type: task
title: "{{title}}"
status: draft
tier: {{tier}}
version: 1.0.0
owner: {{owner}}
assignee:
priority: {{priority}}
traces: {{traces}}
scope:
  - {{path/glob the implementer may change, e.g. services/checkout/**}}
milestone: {{milestone or release}}
depends_on: []
summary: "{{one line}}"
---

# {{title}}

<!-- A task is a contract with the implementer. If a reasonable engineer could implement it in two
     different ways that both match this text, it is not ready. The spec validator checks exactly that. -->

## Goal

{{What will be true when this task is done, in one or two sentences.}}

## Context

- Requirements: {{FR/NFR IDs and the specific acceptance criteria covered}}
- Design: {{ADR/SVC/ARC IDs that constrain the implementation}}
- Contracts: {{contract files and versions}}

## Out of scope

- {{explicitly excluded work}}

## Acceptance criteria

<!-- Copied or refined from the FRs; each maps to at least one automated test. -->
1. **Given** {{...}} **when** {{...}} **then** {{...}}.

## Interfaces and data

{{Exact endpoints, events, schemas, migrations, config keys, feature flags.}}

## NFR budgets

| NFR | Budget for this task | How it is checked |
|-----|----------------------|-------------------|
| {{NFR-xxxx latency}} | {{p99 ≤ 120 ms for this endpoint}} | {{load test in CI}} |

## Test plan

- Unit: {{...}}
- Integration / contract: {{...}}
- Performance / security: {{...}}

## Definition of done

- [ ] All acceptance criteria have passing automated tests
- [ ] Contracts unchanged, or contract change approved
- [ ] NFR budgets verified
- [ ] `stratum scope {{id}}` passes
- [ ] Observability added (metrics, logs, traces) as specified in the service document
- [ ] Code validation passed (independent validator)

## Assumptions

<!-- Must be empty when the task is approved. Every assumption is either confirmed (linked answered question) or removed. -->

## Implementation notes

<!-- Filled by the implementer while working: decisions inside the scope, deviations (should be none). -->
