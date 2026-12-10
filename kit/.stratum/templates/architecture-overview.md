---
id: {{id}}
type: architecture
kind: overview
title: "{{title}}"
status: draft
version: 1.0.0
owner: {{owner}}
traces: {{traces}}
summary: "{{architecture style in one line}}"
---

# {{title}}

<!-- C4 model levels 1-2. Diagrams as code so they are versioned and diffable. -->

## Purpose

{{The big picture: architecture style (modular monolith / microservices / event-driven / cell-based) and why, with ADR links.}}

## System context

```mermaid
flowchart LR
  user[{{Persona}}] --> system[{{System}}]
  system --> ext[{{External system}}]
```

{{Actors, external systems, and the data exchanged with each.}}

## Containers

```mermaid
flowchart LR
  web[{{Web app}}] --> gw[{{API gateway}}]
  gw --> svcA[{{Service A}}]
  svcA --> dbA[({{DB A}})]
  svcA -- events --> bus[[{{Event bus}}]]
```

| Container | Technology | Responsibility | Owned data | Service doc |
|-----------|------------|----------------|------------|-------------|
| {{...}} | {{...}} | {{...}} | {{...}} | {{SVC-xxxx}} |

## Key flows

{{Sequence diagrams for the 3-5 most important journeys (happy path + main failure path).}}

## Cross-cutting concerns

| Concern | Approach | ADR |
|---------|----------|-----|
| Identity and access | {{...}} | |
| Communication (sync/async) | {{...}} | |
| Data consistency | {{see data view}} | |
| Caching | {{...}} | |
| Observability | {{...}} | |
| Deployment and environments | {{...}} | |
| Multi-region / DR | {{...}} | |

## Evolution path

{{How this architecture grows from launch to the 3-year scale ambition: what gets split, sharded or regionalised, and when (with the trigger metrics).}}

## Discussion log
