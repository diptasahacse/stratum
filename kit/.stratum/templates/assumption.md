---
id: {{id}}
type: assumption
title: "{{title}}"
status: open
version: 1.0.0
owner: {{owner}}
traces: {{traces}}
status_note: ""
validate_by: {{YYYY-MM-DD}}
summary: "{{what we take as true without proof, in one line}}"
---

# {{title}}

<!-- An assumption is a decision input we have not proven. Status: open -> validated | invalidated.
     Documents that rely on it trace it, so `stratum impact --what-if` shows the blast radius. -->

## Assumption

{{The statement we treat as true.}}

## Depends on it

{{Which decisions/requirements rely on it (trace them).}}

## How to validate

{{Experiment, data or spike that would prove or disprove it, and by when.}}

## Evidence
