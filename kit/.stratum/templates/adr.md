---
id: {{id}}
type: adr
title: "{{title}}"
status: draft
version: 1.0.0
owner: {{owner}}
traces: {{traces}}
deciders: [{{who decides}}]
summary: "{{chosen option in one line}}"
---

# {{title}}

<!-- Architecture Decision Record (MADR style). Once approved it is immutable:
     to change the decision, write a new ADR and have a human run `stratum supersede OLD NEW`.
     Built with skill stratum-decision. The critic role must review before it is proposed. -->

## Context

{{The situation and the forces at play. What problem forces a decision now? Link the requirements/NFRs/analyses.}}

## Decision drivers

<!-- The criteria, each traced to an ID, with a weight. These become the columns of the trade-off table. -->
| Driver | Source | Weight (1-5) |
|--------|--------|--------------|
| {{e.g. p99 ≤ 300 ms at 5k RPS}} | {{NFR-xxxx}} | {{5}} |
| {{e.g. team already operates PostgreSQL}} | {{ANA-xxxx}} | {{3}} |

## Considered options

1. **{{Option A}}**: {{one-line description}}
2. **{{Option B}}**: {{...}}
3. **{{Option C / do nothing / defer}}**: {{...}}

### Weighted evaluation

| Driver (weight) | Option A | Option B | Option C |
|-----------------|----------|----------|----------|
| {{driver}} ({{w}}) | {{score 1-5 + why}} | | |
| **Weighted total** | | | |

## Decision

Chosen option: **{{Option X}}**, because {{justification tied to the drivers}}.

## Trade-offs

<!-- What we knowingly give up. Be explicit about consistency/availability/latency/cost/complexity. -->
- We accept {{cost/complexity/eventual consistency/lock-in}} in exchange for {{benefit}}.

## Consequences

- Positive: {{...}}
- Negative: {{...}}
- Follow-up work: {{tasks, migrations, new NFRs, risks}}

## Confirmation

<!-- How we will know the decision is being followed and still holds: fitness functions,
     architecture tests, SLO dashboards, review dates, trigger metrics for revisiting. -->
{{e.g. ArchUnit/dependency-cruiser rule; revisit when write QPS > 20k}}

## Critic review

<!-- Filled by the critic role: strongest argument against the decision, risks the author missed. -->

## Discussion log

<!-- YYYY-MM-DD - who - question/objection - resolution -->
