---
name: stratum-architecture
description: Design the system architecture from approved requirements and NFRs - C4 views, service decomposition (modular monolith vs microservices), data ownership, consistency per data set (CAP/PACELC), communication patterns, scaling, security threat model, observability, deployment, cost - with every significant choice recorded as an ADR. Use for "stratum design", system design, architecture, microservices or technology questions.
---

# Architecture (layer 3)

Role: **architect** (`.stratum/agents/architect.md`), challenged by the **critic**. Every design element
traces to the FRs/NFRs it serves. Every significant choice is an ADR (skill `stratum-decision`).
You recommend. The human decides.

## Order of work
1. **Read inputs**: approved FRs, NFRs, capacity estimate, domain analysis (bounded contexts), constraints.
2. **Overview** (`stratum new architecture "System overview" --kind overview --traces <FR/NFR ids>`):
   C4 context and container diagrams as Mermaid, key flows (happy path plus the main failure path),
   cross-cutting concerns, and an **evolution path** from launch to the 3-year scale with trigger metrics.
3. **Decomposition decision (ADR)**: modular monolith vs microservices vs cell-based. Drivers: team
   count and autonomy, independent scaling and deploy needs, data ownership, operational maturity.
   Default recommendation for a new product with one or two teams is a modular monolith with
   enforced module boundaries, so the services can be split out later. Present it; do not impose it.
4. **Services**: `stratum new service "<name>" --traces CAP-x,ADR-y` per service/module. Fill:
   responsibility, owned data (no shared tables), interfaces with contract files (OpenAPI/AsyncAPI/proto),
   dependencies with timeout/retry/circuit-breaker/fallback, consistency model, scaling, failure modes,
   observability and `code_paths`.
5. **Data view** (`--kind data`): data inventory and a **consistency matrix per data set**. Follow
   `references/consistency-and-cap.md`: strong vs eventual, behaviour under partition (CAP), latency vs
   consistency otherwise (PACELC), and the mechanism (single leader, quorum, CRDT, outbox, saga, idempotency keys).
6. **Security view** (`--kind security`): assets, trust boundaries, STRIDE threat model per flow, controls, privacy.
7. **Reliability**: SLOs per user-facing capability (skill `stratum-reliability`).
8. **Other views as needed**: integration, deployment/environments, observability, cost model.
9. **Technology selection**: one ADR per significant choice (skill `stratum-decision` + `references/tech-selection.md`).

## Patterns and checklists
- `references/patterns.md`: communication, data and resilience patterns with when to use / when not to.
- `references/scale-checklist.md`: what to check before calling a design ready for large scale.

## Rules
- No technology appears in a view without an ADR that chose it, or a constitution rule that mandates it.
- Name the trade-off of every choice in the document, not only in the chat.
- Unknown numbers go back to analysis as questions. Do not design around a guess.
- The critic reviews every ADR and the overview before they are proposed. Record the review in the doc.

## Done when
`stratum gate 3` passes for the slice being built: approved views, ADRs, services with SLOs, every NFR addressed.
