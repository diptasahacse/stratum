---
id: {{id}}
type: change
title: "{{title}}"
status: draft
version: 1.0.0
owner: {{owner}}
traces: {{traces}}
affects: {{affects}}
summary: "{{the change in one line}}"
---

# {{title}}

<!-- A change request is the only way to change approved documents. Run `stratum impact <ID>` for every
     affected document and paste the result below. Skill: stratum-change. -->

## Motivation

{{What happened (new information, incident, failed validation, business change) and why the current approved documents are no longer right.}}

## Proposed change

| Document | Current | Proposed |
|----------|---------|----------|
| {{FR-xxxx}} | {{...}} | {{...}} |

## Impact

```
{{output of stratum impact <ID> for each affected document}}
```

- Documents needing re-approval: {{...}}
- Code / data migration: {{...}}
- Schedule and cost: {{...}}
- Risks: {{...}}

## Alternatives

{{Including "do not change".}}

## Rollout

{{Order of document updates, implementation tasks, migration and communication.}}

## Discussion log
