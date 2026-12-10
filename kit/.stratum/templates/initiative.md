---
id: {{id}}
type: initiative
title: "{{title}}"
status: draft
level: enterprise
version: 1.0.0
owner: {{owner}}
traces: {{traces}}
repos: []
children: []
summary: "{{one line}}"
---

# {{title}}

<!-- A cross-repository initiative (an epic that spans many services/teams). It usually lives in the
     registry repository. Each participating repository has its own work items that trace this ID;
     list them in `children` (namespaced IDs, e.g. PAY-WI-0012). `stratum initiative status {{id}}`
     shows progress from the registry. Skill: stratum-enterprise. -->

## Goal

{{What changes for users/the business, and which goals/capabilities it serves.}}

## Scope

| Repository / namespace | Services | Change | Owner team |
|------------------------|----------|--------|------------|
| {{PAY}} | {{PAY-SVC-0003}} | {{new API v2}} | {{payments}} |

## Rollout plan

1. {{Contracts first: publish v2 alongside v1 (expand)}}
2. {{Consumers migrate (each repo: a work item)}}
3. {{Remove v1 after all consumers moved (contract)}}

Coordination: {{release train / feature flags / migration windows}}

## Risks and dependencies

- {{...}}

## Discussion log
