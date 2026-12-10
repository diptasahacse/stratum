---
id: {{id}}
type: analysis
kind: domain
title: "{{title}}"
status: draft
version: 1.0.0
owner: {{owner}}
traces: {{traces}}
summary: "{{bounded contexts in one line}}"
---

# {{title}}

<!-- Domain-driven analysis: discover the business domain before any service exists.
     The output drives capabilities (CAP), the glossary and later the service boundaries. -->

## Question

{{What are the core business domains, and where are the natural boundaries?}}

## Findings

### Domain events (event-storming lite)

<!-- Past-tense business events in time order: OrderPlaced, PaymentCaptured, ... -->
| # | Event | Triggered by (actor/command) | Data carried | Policy / reaction |
|---|-------|------------------------------|--------------|-------------------|
| 1 | {{EventName}} | {{actor/command}} | {{fields}} | {{what happens next}} |

### Aggregates and invariants

| Aggregate | Invariants (must always hold) | Owner context |
|-----------|-------------------------------|---------------|
| {{Order}} | {{total = sum(lines); cannot ship unpaid}} | {{Ordering}} |

## Bounded contexts

| Context | Type (core / supporting / generic) | Responsibility | Key aggregates | Upstream / downstream |
|---------|------------------------------------|----------------|----------------|-----------------------|
| {{Ordering}} | core | {{...}} | {{Order}} | {{...}} |

<!-- Context map relationships: customer-supplier, conformist, anti-corruption layer, shared kernel, published language. -->

## Ubiquitous language

| Term | Meaning in this domain | Not to be confused with |
|------|------------------------|-------------------------|
| {{Term}} | {{definition}} | {{...}} |

## Recommendation

{{Proposed capability map and candidate boundaries. Core contexts deserve the most investment.}}

## Open questions

## Discussion log
