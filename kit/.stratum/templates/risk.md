---
id: {{id}}
type: risk
title: "{{title}}"
status: open
severity: {{low|medium|high|critical}}
likelihood: {{low|medium|high}}
owner: {{owner}}
traces: {{traces}}
summary: "{{one line}}"
---

# {{title}}

## Description

{{If <cause>, then <event>, resulting in <consequence>.}}

## Impact

{{Who or what is affected and how badly: users, revenue, compliance, schedule.}}

## Mitigation

{{Actions that reduce likelihood or impact, with owners. Link the tasks or ADRs that implement them.}}

## Contingency

{{What we do if it happens anyway.}}

## Triggers / early warning

{{Signals that tell us the risk is materialising.}}
