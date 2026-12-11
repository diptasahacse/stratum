---
name: stratum-decision
description: Bring any significant decision to the human as an Architecture Decision Record - context, weighted decision drivers traced to FRs/NFRs, at least two options, a scored trade-off table, a recommendation, consequences and a critic review - then record the outcome. Use for "stratum decide", technology selection, trade-offs, or whenever a choice has lasting consequences.
---

# Decisions and ADRs

Roles: **architect** writes, **critic** attacks, the **human** decides.

## When an ADR is required
- Technology selection (language, framework, datastore, broker, cloud service, major library)
- Architecture style, service boundaries, data ownership, consistency model, communication style
- Anything costly to reverse, security-relevant, or contradicting an earlier decision
- Dependency work with `major: true`
- Retroactive: documenting an existing choice in a brownfield project (`origin: retroactive`)

## Procedure
1. `stratum new adr "<decision as a question or verb phrase>" --traces <FR/NFR/ANA ids>`.
2. **Context**: forces, constraints, and why now.
3. **Decision drivers**: each with its source ID and a weight from 1 to 5, agreed with the user
   (ask if unsure: "is cost or latency more important here?").
4. **Options**: at least 2, usually 3. Include "keep current / defer" when realistic. Use
   `references/tech-selection.md` for technology comparisons.
5. **Weighted evaluation**: score 1-5 per driver with a one-line reason each. Show the weighted total. The
   total informs the decision but does not make it. Say so if a qualitative factor outweighs the arithmetic.
6. **Recommendation**: chosen option, why, and what would make you change it (trigger metrics).
7. **Trade-offs and consequences**: what we give up, follow-up work, new risks, migration.
8. **Confirmation**: how we will know it holds, e.g. fitness functions (dependency rules, SLO
   dashboards) and a review date.
9. **Critic review** (role critic, ideally a fresh context): the strongest argument against, missing
   options, hidden costs, failure scenarios. Record it in the ADR and answer each point.
10. `stratum check` → `proposed` → decision brief (5-10 lines plus the table) → the human approves or
    asks for changes. Record discussion points in the Discussion log.

## After approval
- An approved ADR is immutable. A new decision needs a new ADR, and the human runs `stratum supersede OLD NEW`.
- Propose a foundation memory fact: "<choice> [src: ADR-x]".

## Assumptions and impact
Every input you cannot prove is an assumption: `stratum new assumption "..."`, and decisions that rely on it
trace it. If it is later invalidated, lint lists everything that relied on it. Before changing any approved
decision or requirement, run `stratum impact <ID> --what-if` and include the result in the change request.
Each ADR states the runway: which next/later capabilities (horizons) it must not block.
