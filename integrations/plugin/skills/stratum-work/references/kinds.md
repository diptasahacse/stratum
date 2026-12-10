# Work-kind playbooks

Defaults live in the CLI and can be overridden in `[work.kinds.<kind>]`. Template: `.stratum/templates/work-<kind>.md`.

## feature (tier 2, 2 checkpoints)
- Before code: FRs with Given/When/Then acceptance criteria (new FRs or a CR to existing ones), NFR
  impact, and an ADR if the architecture changes. Usually child tasks.
- Evidence: one passing automated test per acceptance criterion; NFR budgets checked.
- Traces: requirement, capability or change.

## bugfix (tier 1, 1 checkpoint)
- Reproduce first: exact steps plus a failing automated test. Then the root cause (file:line, why), then
  the smallest fix of the cause, with its blast radius.
- If no document specifies the expected behaviour, it is a **spec gap**: ask, and update the FR through a CR.
- Evidence: the regression test failed before the fix and passes after it.
- Traces: requirement, service, nfr or capability.

## improvement: refactor, code quality, tech debt (tier 1)
- State "behaviour preserved": which interfaces and tests must stay unchanged. Add characterization
  tests first where coverage is missing.
- If module boundaries, data ownership or public contracts change, it is tier 3 with an ADR.
- Evidence: all pre-existing tests pass unmodified; the measurable improvement is shown.

## dependency: package version control (tier 1; major → ADR)
- List every package added or upgraded in `packages:` (`name@version`). Only these may change: CI runs `stratum deps check`.
- Changelog review (breaking changes between the versions), advisories fixed or introduced, licence,
  transitive changes, rollback.
- `major: true` (major version of a core framework, or a new category of package) requires an ADR in the packet.
- Evidence: build and full tests pass, lockfile regenerated, deps check passes, licences allowed.
- Batch routine patch updates into one work item per ecosystem per week rather than many tiny ones.

## performance: optimisation (tier 2)
- `baseline` (measured) and `target` (from an NFR/SLO) are required fields. No measurement, no optimisation.
- One hypothesis per change, the same measurement method before and after, and no regression of other budgets.
- If caching, consistency or the data layout changes: ADR.
- Evidence: a before/after table with the same method and environment.

## security (tier 1, expedited)
- Keep exploit details private until fixed. Fix the class of bug, and update the threat model if it is a new class.
- Evidence: an exploit/regression test fails before and passes after; the scan is clean; detection added.

## migration: data or schema (tier 2, 2 checkpoints)
- Expand → migrate → contract; batched, throttled, resumable; backup and restore verified; dry run on
  production-like data; rollback rehearsed.
- Evidence: dry-run output with duration and row counts; rollback rehearsal result.

## infra: infrastructure, CI/CD, configuration (tier 1)
- Must match the deployment view and ADRs. Plan before apply; attach the plan output. Never put secret values in documents.
- Evidence: plan/apply output or pipeline run link; health checks green.

## hotfix: production incident (tier 1, expedited)
- Smallest safe fix first, still approved on the PR and still validated (spec validation may be short).
- `postmortem_due` is set automatically. An approved `analysis --kind postmortem` tracing the hotfix must
  exist by then, or lint fails. Postmortem action items become work items, CRs or NFR/SLO changes.

## docs (tier 0)
- Documentation-only changes. No code in scope. Lint must pass.

## Custom kinds
Add `[work.kinds.<name>]` to config (tier, checkpoints, traces, sections, fields, evidence) and a template
`work-<name>.md` that contains `## Request` plus the listed sections.
