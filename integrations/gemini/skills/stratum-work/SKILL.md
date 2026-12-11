---
name: stratum-work
description: Turn any request from a person - new feature, bug or error, refactor/code improvement, package upgrade, performance optimisation, security fix, data migration, infra/CI change, production hotfix, docs - into an approved work item, implemented, validated and delivered as a pull request. Use whenever the user asks for a change to an existing system, in any words or language.
---

# Any request → work item → PR

Role: **orchestrator** (`.stratum/agents/orchestrator.md`). The user only answers questions, approves,
and reviews the PR. You never skip a step, and you never guess.

## 0. Preflight
- `stratum next`. Note `[autonomy]` and `[language]`. Fix lint errors that touch this area first.
- Git: the working tree is clean, and you are on the default branch, up to date.

## 1. Intake and classification
- Capture the request **verbatim** (it goes into `## Request` via `--request`).
- Choose the kind: feature, bugfix, improvement, dependency, performance, security, migration, infra,
  hotfix, docs (or a custom kind from config). Playbooks: `references/kinds.md`.
- Propose a tier (0-3). Raise it when the change touches architecture, contracts, data shape, security or money.
- With `autonomy.work_intake = "propose"`, confirm kind and tier with the user in one line before continuing.

## 2. Context (read, don't guess)
- `.stratum/memory/index.md` → the relevant FR/NFR/ADR/SVC documents.
- `stratum owner <paths>` for the code you expect to touch. If the area is not documented (brownfield),
  write a minimal retroactive service document for that area first ("document on touch"), then continue.
- Read the actual code, tests and contracts involved.

## 3. Clarify
Ask only what the documents and code cannot answer. Ask at most 5 questions in one message, each with
options when you can see them. Unanswered questions that block the work become `Q` documents
(`--blocks WI-x`). Wait for answers.

## 4. Spec packet
1. `stratum new work "<title>" --kind <kind> --traces <ids> --request "<verbatim>"`.
2. Fill every section of the kind's template. Each kind's must-haves are listed in `references/kinds.md`.
3. New or changed upstream documents:
   - New behaviour: new FRs (`stratum new requirement`).
   - Change to an approved FR/NFR/ADR: a change request (skill `stratum-change`). Never edit approved files.
   - Architecture-level choice (tier 3, or dependency `major: true`): an ADR (skill `stratum-decision`).
   List them in the work item's `packet: [...]`.
4. Tier 0-1: set `scope` (and `packages` for dependency work) on the work item; it is executed directly.
   Tier 2-3: create child tasks tracing the work item (skill `stratum-planning`). Each task gets its own scope.
5. `stratum check` every document, then `stratum propose <all packet IDs>`.

## 5. Checkpoint 1: approval
- Branch: `git checkout -b $(stratum pr branch WI-x)`, then commit the documents.
- With `autonomy.open_pr = "act"`: push and open a **draft PR** with `stratum pr body WI-x --out pr.md`
  (`gh pr create --draft --title "$(stratum pr title WI-x)" --body-file pr.md`, or your tool's PR feature).
- Give the decision brief in chat and ask the human to approve: `/stratum approve WI-x --packet` on the PR,
  or `stratum approve WI-x --packet` in a terminal. Kinds with 1 checkpoint may do this on the final PR,
  but code still waits for approval.

## 6. Validate the spec
A validator in a fresh context (another subagent or session, ideally another model) runs
`stratum validation <id> --kind spec`, fills the checklist with evidence, and sets the verdict. On fail:
fix the spec, re-propose, re-approve.

## 7. Implement
Skill `stratum-implement` per executable unit (the work item itself, or each child task).

## 8. Validate the code
Skill `stratum-validate` (`--kind code`), by someone other than the implementer, with the kind's required evidence.

## 9. Deliver
- `stratum lint`, `stratum status`, `stratum scope WI-x --base origin/main`, `stratum deps check --item WI-x`,
  `stratum contracts check --item WI-x` (when APIs/events change).
- Update the PR body (`stratum pr body WI-x --out pr.md`), mark it ready for review, put the PR URL in `pr:`.
- Tell the user, in their language mix, what changed, what evidence exists, and what they must review.
- After merge: `stratum mark WI-x done` (all child tasks done), and update `working.md`. For a hotfix, the
  postmortem is still due by `postmortem_due`.

## Stop rules
Stop and ask when: the scope must grow, a new package is needed, an approved document seems wrong,
a test reveals unspecified behaviour, or a validation fails twice.

## Spikes and test-first
- A request that needs an experiment before anyone can decide: `--kind spike` (time-boxed, output is a
  decision in a Q/ASM/ADR, never production code).
- Feature, bugfix, improvement, performance and security work: write the failing acceptance tests first and
  get `stratum validation <ID> --kind test-first` from the validator before coding.
- Scoped layout: create documents with `--component <name>` (or trace a component's document and the engine
  places it); work across components starts as `stratum new xchange`.
