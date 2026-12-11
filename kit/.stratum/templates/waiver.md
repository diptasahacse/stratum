---
id: {{id}}
type: waiver
title: "{{title}}"
status: draft
version: 1.0.0
owner: {{owner}}
traces: {{traces}}
rule: {{the rule or ADR being waived, e.g. PLT-ADR-0001}}
expires: {{YYYY-MM-DD}}
summary: "{{which rule is waived, for whom, until when}}"
---

# {{title}}

<!-- An approved, time-limited exception to a platform rule or ADR. Expired waivers fail lint. -->

## Rule

{{The rule and its source.}}

## Exception

{{What is allowed instead, for which component.}}

## Reason

{{Why the rule does not fit here.}}

## Mitigation

{{How the risk is controlled until it expires.}}
