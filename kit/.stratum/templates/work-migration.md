---
id: {{id}}
type: work
kind: migration
title: "{{title}}"
status: draft
tier: {{tier}}
version: 1.0.0
owner: {{owner}}
assignee:
traces: {{traces}}
packet: []
scope:
  - {{migration scripts and code paths}}
branch: {{branch}}
pr:
summary: "{{one line}}"
---

# {{title}}

<!-- Data / schema migration playbook. Prefer expand → migrate → contract so every step is backward compatible
     and can be rolled back. Large tables: batch, throttle, make it resumable. -->

## Request

{{request}}

## Migration plan

1. Expand: {{add new columns/tables, dual-write}}
2. Migrate: {{backfill in batches of N, throttle, resumable}}
3. Contract: {{remove old paths after verification}}

## Rollback plan

{{Exactly how each step is undone and the point of no return (if any).}}

## Backup

{{Backup/snapshot taken before, verified restore, RPO.}}

## Dry run

{{Environment and dataset used for the dry run; attach output, duration and row counts.}}

## Acceptance criteria

1. Dry run on {{environment}} completes in under {{duration}} with matching row counts.
2. Rollback rehearsed successfully.
3. {{no downtime / downtime window}}

## Implementation notes
