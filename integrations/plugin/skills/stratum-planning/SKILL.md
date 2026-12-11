---
name: stratum-planning
description: Break approved requirements and design into exact, verifiable tasks (or work items) with scope, acceptance criteria, interfaces, NFR budgets, test plans and dependencies, ready for independent spec validation. Use for "stratum plan", task breakdown, sprint/milestone planning.
---

# Planning (layer 4)

Role: **planner** (`.stratum/agents/planner.md`).

## Inputs
Approved FRs/NFRs, ADRs, service documents, contracts, and the slice/milestone the user chose.

## Breakdown rules
- **Vertical slices**: each task delivers observable behaviour end to end where possible, not "build the
  DB layer". Infrastructure-only tasks are allowed when a slice needs them first.
- **INVEST**: independent, negotiable (before approval), valuable, estimable, small (1-3 days of work for
  an agent and a reviewer), testable.
- **One owner service per task** where possible. Cross-service changes are split along contracts, and the
  contract change comes first.
- **Scope** = the exact path globs the implementer may change (check with `stratum owner`). Narrow is better.
- **Acceptance criteria** are copied or refined from the FRs. None may be dropped silently: the spec
  validator checks coverage.
- **NFR budgets** per task, e.g. "this endpoint p99 ≤ 120 ms of the 300 ms journey budget".
- **Dependencies** in `depends_on`. Order the backlog so contracts and migrations come first.
- **Tier** per task: 0 trivial, 1 small, 2 feature, 3 architectural. When unsure, take the higher tier.

## Procedure
1. Propose the breakdown as a table first (ID, title, traces, scope, depends_on, tier, size) and ask the user to adjust it.
2. Then `stratum new task "<title>" --traces FR-x,SVC-y --priority ...` for each, filled completely.
   For a single request from a person, use a work item instead (skill `stratum-work`).
3. `stratum check` each → `proposed` → one decision brief → the human approves (or `--packet` via a work item).
4. After approval, each task needs an independent spec validation before implementation (skill `stratum-validate`).

## Done when
`stratum gate 4` shows every must-have FR covered by approved work for the chosen slice.

## Readiness review (before Build)
For every slice of tier 2+ work: `stratum new readiness "<slice>" --traces <WI/XCH IDs>` listing every
decision (ADR/FR/Q IDs), open items (must be empty, or a `spike`), assumptions (ASM) and their status, the
test plan (TPL) with failing acceptance tests, and `stratum impact --what-if` results. The human approves it;
only then does Build start. Unknowns that thinking cannot settle become `stratum new work "..." --kind spike`.
Work that spans components: `stratum new xchange` at product level, one child work item per component,
contracts first.
