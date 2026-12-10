---
id: {{id}}
type: work
kind: infra
title: "{{title}}"
status: draft
tier: {{tier}}
version: 1.0.0
owner: {{owner}}
assignee:
traces: {{traces}}
packet: []
scope:
  - {{infra/CI/config paths}}
branch: {{branch}}
pr:
summary: "{{one line}}"
---

# {{title}}

<!-- Infrastructure / CI / configuration playbook. Changes must match the deployment view and ADRs.
     Prefer plan-then-apply (Terraform plan, helm diff) and attach the plan output as evidence. -->

## Request

{{request}}

## Change

{{What changes in which system: IaC module, pipeline, config key, quota, secret (never the secret value).}}

## Environments

| Environment | Applied how | When | Who approves |
|-------------|-------------|------|--------------|
| {{staging}} | {{pipeline}} | {{...}} | {{...}} |

## Rollback plan

{{How to revert quickly; what state cannot be reverted.}}

## Acceptance criteria

1. {{plan/diff output reviewed and attached}}
2. {{health checks green after apply}}

## Implementation notes
