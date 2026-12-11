---
name: stratum-validate
description: Independently validate a task or work item - before code (spec validation - is it unambiguous, complete, traceable, consistent, testable?) and after code (code validation - does the change do exactly what was approved, with evidence for every criterion?). Use for "stratum validate <ID>", and always in a fresh context separate from the implementer.
---

# Validation

Role: **validator** (`.stratum/agents/validator.md`). You are independent: never validate work you
wrote, and prefer a different model or a fresh session. Every judgement cites evidence. "Looks fine"
is not evidence.

## Spec validation (before any code)
1. `stratum validation <ID> --kind spec --validator <your name>`.
2. Read the item, its traces, the ADRs, the service document and the contracts.
3. Fill every checklist row with pass/fail and evidence (quote the line or ID). The key test: would
   two competent engineers build materially the same thing from this text? If not, list exactly where they would diverge.
4. Kind-specific inputs must be real: reproduction (bugfix), measured baseline and target (performance),
   packages and changelog (dependency), rollback and dry run (migration).
5. Set `verdict: pass|fail` in the frontmatter, then `stratum mark <VAL-ID> final`, and write findings with severity
   (blocker/major/minor) and a suggested fix.

## Code validation (after implementation, status in-review)
1. `stratum validation <ID> --kind code --validator <your name>`. You must not be the `assignee`.
2. Run, do not just read: the test suite, `stratum scope <ID> --base origin/main`,
   `stratum deps check --item <ID>`, contract diffs, and benchmarks when the kind needs them.
   Paste command output into "Commands run".
3. Fill the checklist and the **Kind evidence** table (prefilled from the work kind).
4. Check that the code does exactly what was approved: no missing behaviour, no extra features, no
   silent scope growth, no TODOs without a work item.
5. Verdict. Pass: the implementer may set `done`. Fail: findings go back, and the item returns to `in-progress`.

## Rules
- The validation is tied to the content hash of the item. If the item changes, validate again.
- Do not fix the code yourself during a validation. Report it.
- After two failed validations on the same item, escalate to the human with a summary.

## Rounds before and after code
| Round | Command | Checks |
|---|---|---|
| R1 doc lint | `stratum lint` | completeness, measurable NFRs, ambiguous words (AMBIGUOUS) |
| R2 critic | `stratum validation <ID> --kind doc-review` | contradictions, missing edge cases, decision briefs |
| R3 walkthrough | `stratum validation <ID> --kind walkthrough` | every elicitation scenario answered by approved docs |
| R4 test-first | `stratum validation <ID> --kind test-first` | every AC has a test, tests fail before the code |
| R5-R7 | `--kind code`, `stratum new integration`, NFR tests | code, cross-component flows, non-functional |
Spec validation still precedes implementation; test-first sits between spec validation and coding.
