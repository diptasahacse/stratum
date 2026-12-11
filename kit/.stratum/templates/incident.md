---
id: {{id}}
type: incident
title: "{{title}}"
status: open
version: 1.0.0
owner: {{owner}}
traces: {{traces}}
severity: {{sev1|sev2|sev3}}
started: {{YYYY-MM-DDTHH:MM}}
resolved:
summary: "{{what broke, in one line}}"
---

# {{title}}

<!-- Stage 14. Record while it happens; the postmortem is an analysis of kind postmortem. -->

## Summary

{{What users saw.}}

## Timeline

{{Times and actions.}}

## Impact

{{Users, money, SLO budget.}}

## Resolution

{{What fixed it; follow-up work items.}}
