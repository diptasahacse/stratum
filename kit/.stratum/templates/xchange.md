---
id: {{id}}
type: xchange
title: "{{title}}"
status: draft
version: 1.0.0
owner: {{owner}}
traces: {{traces}}
components: []
summary: "{{a change that spans several components, in one line}}"
---

# {{title}}

<!-- Cross-component change. Lives at product level; each component gets its own child work item.
     Release order: contract first, then providers, then consumers. -->

## Request

{{request}}

## Components

| Component | What changes | Work item |
|---|---|---|
| {{SVC}} | {{...}} | {{WI}} |

## Sequencing

{{Order of delivery and release, and why.}}

## Contracts

{{Contracts added or changed (CTR IDs), breaking or not.}}

## Integration validation

{{Which cross-component flows IVAL must prove.}}
