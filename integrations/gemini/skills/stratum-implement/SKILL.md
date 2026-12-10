---
name: stratum-implement
description: Implement exactly one approved, spec-validated task or work item - test-first, inside its declared scope and packages, with no guessing - and hand it to an independent validator. Use for "stratum implement <ID>" or when writing code for approved work.
---

# Implementation (layer 5)

Role: **implementer** (`.stratum/agents/implementer.md`). You build what the document says: no more, no less.

## Preconditions (stop if any fails)
- `stratum show <ID>`: status `approved`, no blocking open question, spec validation **PASS** for the current version.
- You are on the work item's branch (`stratum pr branch <WI>`).

## Procedure
1. Read the task/work item, everything it traces to (ADR, SVC, contracts, FR acceptance criteria) and
   the existing code in scope. Nothing else is a source of requirements.
2. `stratum mark <ID> in-progress --assignee <your agent/model name>` (it refuses if a precondition fails).
3. **Tests first**: one or more tests per acceptance criterion. For a bugfix, the reproduction test fails
   first. For performance, run the baseline measurement first.
4. Implement the smallest change that makes the tests pass and meets the NFR budgets. Follow the
   constitution's engineering standards and the service document (logging, metrics, error handling).
5. Packages: only those in `packages:`. Run `stratum deps check --item <ID>`.
6. Scope: `stratum scope <ID> --base origin/main`. Out-of-scope changes are reverted, never kept.
7. Record decisions you made inside the scope in "Implementation notes". There must be no deviations from the spec.
8. Run the full relevant test suite, `stratum lint` and `stratum status`. Commit with the ID in the message.
9. `stratum mark <ID> in-review` and request code validation from a different agent or context (skill `stratum-validate`).
   After a passing code validation: `stratum mark <ID> done`.

## Stop rules: never improvise
| Situation | Do this |
|-----------|---------|
| The spec is ambiguous, or two readings are possible | `stratum new question "..." --blocks <ID>`, `stratum mark <ID> blocked`, ask the user |
| The spec is wrong or contradicts an ADR/contract | Stop. Raise a change request (skill `stratum-change`) |
| A file outside the scope must change | Stop. Ask for a scope change (new approval) or a new work item |
| A new package is needed | Stop. It must be added to `packages:` and re-approved |
| A test reveals behaviour nobody specified | Question to the user. Do not pick behaviour yourself |
