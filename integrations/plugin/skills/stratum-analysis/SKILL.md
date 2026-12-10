---
name: stratum-analysis
description: Turn an approved vision into executable requirements - domain analysis (bounded contexts, events, ubiquitous language), feasibility (technical, economic, legal, operational, schedule), capability map, user journeys, functional requirements with acceptance criteria, risks, prioritisation. Use when the user says "stratum analyze" or asks how a vision or topic can be realised.
---

# Analysis (layer 2)

Role: **analyst** (`.stratum/agents/analyst.md`). You answer "how can this vision really be executed,
and exactly what must the system do?" Run only the analyses the user asks for, or the ones the
gate needs. Say which ones you plan to run, and why, before starting.

## Analyses (each is `stratum new analysis "<title>" --kind <kind> --traces <VIS/GOAL ids>`)
| Kind | Answers | Key output |
|------|---------|-----------|
| domain | What are the business domains and boundaries? | domain events, aggregates + invariants, bounded contexts, ubiquitous language → glossary |
| feasibility | Can it be done under the constraints? | per dimension: technical, economic, legal, operational, schedule → go / conditions / no-go |
| capacity | How big? | handled with skill `stratum-nfr` |
| competitor | What exists, and how do we differ? | comparison table, gaps |
| compliance | Which laws and standards apply? | obligations → NFRs (compliance/privacy/security) |
| build-vs-buy | Build, buy, or use open source? | options with total cost and lock-in |
| journey | How do users move through the product? | step-by-step journeys per persona, pain points, edge cases |

Rules:
- Facts first, each with a source (user, document, data, code). Mark interpretations as such.
- Research outside facts only with the tools you have, and cite them. If you cannot verify something, ask.
- Every condition or uncertainty becomes a RISK or a Q document. Never bury it in prose.

## Capabilities and functional requirements
1. Capability map from the domain analysis: `stratum new capability "<Checkout>" --traces GOAL-x --priority ...`.
2. FRs per capability: `stratum new requirement "<behaviour>" --traces CAP-x --priority must|should|could|wont`.
   - Description as a user story. **Acceptance criteria** in Given/When/Then: numbered, testable, with
     observable results, including the error behaviour.
   - Business rules with their source, data touched (with PII classification), edge cases
     (empty, duplicate, concurrent, timeout, partial failure, large input).
   - Priority comes from the user, never from you. Propose MoSCoW, then ask.
3. Link the NFRs that apply (skill `stratum-nfr` writes them).
4. Release slicing: propose an MVP cut as a table (FR, priority, slice), then ask.

## Present
Bring the analyses and FRs as one decision brief per capability: key findings, decisions needed, risks.
Set `status: proposed` only after `stratum check` passes.

## Done when
`stratum gate 2` items for capabilities, FRs, domain/feasibility/capacity are cleared, or the user has
decided to move on with a slice ("local" gate mode).
