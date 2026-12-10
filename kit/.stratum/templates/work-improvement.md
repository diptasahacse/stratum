---
id: {{id}}
type: work
kind: improvement
title: "{{title}}"
status: draft
tier: {{tier}}
version: 1.0.0
owner: {{owner}}
assignee:
traces: {{traces}}
packet: []
scope:
  - {{path/glob being improved}}
branch: {{branch}}
pr:
summary: "{{one line}}"
---

# {{title}}

<!-- Refactor / code-quality / tech-debt playbook. Behaviour must not change. If module boundaries,
     data ownership or a public contract change, it is architectural (tier 3): write an ADR. -->

## Request

{{request}}

## Motivation

{{The concrete problem: complexity, duplication, coupling, slow builds, hard-to-test code. Measure it if you can
(cyclomatic complexity, file size, build time, defect history).}}

## Behaviour preserved

- Public interfaces unchanged: {{list}}
- Existing tests that must pass unchanged: {{suite/paths}}
- Characterization tests to add first (where coverage is missing): {{...}}

## Acceptance criteria

1. All pre-existing tests pass without modification.
2. {{measurable improvement, e.g. module X no longer imports Y; function under 50 lines}}

## Implementation notes
