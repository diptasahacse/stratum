---
id: {{id}}
type: work
kind: security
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
summary: "{{one line, without exploit details if the repository is public}}"
---

# {{title}}

<!-- Security fix playbook. Keep exploit details out of public places until fixed (use your private
     security tracker and link it). Update the threat model (architecture view, kind security) if a new
     threat class was found. -->

## Request

{{request}}

## Vulnerability

{{Class (e.g. IDOR, SQLi, SSRF, secret leak), affected component, how it was found, private tracker link.}}

## Severity

{{CVSS or internal rating, exploitability, data/users exposed, regulatory impact.}}

## Fix approach

{{Fix the class of bug, not only the instance. Defence in depth added.}}

## Acceptance criteria

1. An exploit/regression test fails before the fix and passes after it.
2. Security scan clean for the affected component.
3. {{logs/alerts added to detect attempts}}

## Implementation notes
