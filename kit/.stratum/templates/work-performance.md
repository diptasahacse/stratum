---
id: {{id}}
type: work
kind: performance
title: "{{title}}"
status: draft
tier: {{tier}}
version: 1.0.0
owner: {{owner}}
assignee:
traces: {{traces}}
packet: []
baseline: "{{measured number with unit, e.g. p99 = 840 ms at 1,200 RPS}}"
target: "{{target from the NFR/SLO, e.g. p99 <= 300 ms at 1,200 RPS}}"
scope:
  - {{path/glob being optimised}}
branch: {{branch}}
pr:
summary: "{{one line}}"
---

# {{title}}

<!-- Optimisation playbook: no optimisation without a measured problem and a target from an NFR/SLO.
     Measure → hypothesise → change one thing → measure again with the SAME method. If the fix changes
     consistency, caching semantics or data layout, write an ADR. -->

## Request

{{request}}

## Baseline

{{Measured numbers, tool, environment, dataset, date. Attach profile/flame graph links.}}

## Target

{{Target and the NFR/SLO it comes from (ID). Budgets that must NOT regress: memory, cost, other endpoints.}}

## Hypothesis

{{Where the time/resource goes and why, based on the profile. One hypothesis per change.}}

## Measurement method

{{Exact command/script, load profile, warm-up, number of runs, how results are compared.}}

## Acceptance criteria

1. Measured with the method above, the result meets the target.
2. No other NFR budget regresses beyond {{x}}%.

## Results

<!-- Filled after the change: before/after table with the same method. -->

## Implementation notes
