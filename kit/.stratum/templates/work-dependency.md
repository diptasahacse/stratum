---
id: {{id}}
type: work
kind: dependency
title: "{{title}}"
status: draft
tier: {{tier}}
version: 1.0.0
owner: {{owner}}
assignee:
traces: {{traces}}
packet: []
packages:
  - {{name@new-version, one per package added or upgraded}}
major: false
scope:
  - {{manifest and lockfile paths, plus code that must change}}
branch: {{branch}}
pr:
summary: "{{one line}}"
---

# {{title}}

<!-- Package version control playbook. Only packages listed in `packages:` may be added or upgraded:
     `stratum deps check` enforces it in CI. A major version of a core framework, or a brand-new package
     category, sets `major: true` and needs an ADR. -->

## Request

{{request}}

## Packages

| Package | From | To | Type (patch/minor/major/new) | Why |
|---------|------|----|------------------------------|-----|
| {{name}} | {{old}} | {{new}} | {{...}} | {{CVE / feature / EOL}} |

## Changelog review

{{Breaking changes and deprecations between the versions, with links to release notes. What code must change.}}

## Security and license

- Advisories fixed / introduced: {{CVE ids or none}}
- Licence: {{licence}} (allowed: {{yes/no per policy}})
- Transitive dependency changes worth noting: {{...}}

## Rollback

{{How to revert: previous lockfile, feature flag, deploy rollback.}}

## Acceptance criteria

1. Build and the full test suite pass.
2. Lockfile regenerated; `stratum deps check` passes.
3. {{runtime check, e.g. smoke test in staging}}

## Implementation notes
