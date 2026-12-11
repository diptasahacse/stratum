<!-- stratum:begin -->
# Stratum: instructions for every AI agent working in this repository

This project follows **Stratum**, a documentation-first, approval-gated workflow. Documents in
`docs/` are the source of truth. Code is derived from approved documents. **You never guess.**
Full process: `.stratum/WORKFLOW.md`. Read it once per session if you have not.

CLI (standard-library Python, works from any tool): `python3 .stratum/bin/stratum.py <command>`,
written below as `stratum <command>`. On Windows use `py` or `python` instead of `python3`.

## Every session
1. Run `stratum next`. It prints the autonomy and language settings, pending approvals, open
   questions, work in flight and the earliest open gate. If you cannot run commands, read `STATUS.md`.
2. Read `.stratum/memory/working.md`, `foundation.md` and `preferences.md`.
3. Read `.stratum/memory/index.md` (in large projects a summary plus `.stratum/memory/index/<domain>.md`),
   then open **only** the documents the request needs. Use `stratum search "<words>"` to find documents and
   `stratum owner <path>` to see which service and decisions govern a file.
4. Pick the skill for the request (table below) and follow its `SKILL.md` (`.stratum/skills/`, also in
   `.agents/skills/` and your tool's own skills folder or plugin).
5. Before you finish: update `.stratum/memory/working.md`, propose memory updates, run `stratum lint` and `stratum status`.

## Language
Follow `[language]` in `.stratum/config.toml`. With `discussion = "mirror"`, reply in the user's own
language mix: Bangla, English, Bangla-English mixed, or romanised Bangla. Write documents in
`documents` language. Technical terms (FR, NFR, SLO, ADR, API and code names) stay in English.

## Hard rules
- **Approval is human-only.** Never set `approved`, `superseded`, `deprecated` or `rejected` yourself.
  Never edit `.stratum/approvals.jsonl`. Never run `stratum approve`, `reject` or `supersede`. Set
  `status: proposed` and ask the human to approve in a terminal or with `/stratum approve <ID>` on the PR.
- **No guessing.** If a fact, number, priority, behaviour or decision is missing, create a question
  (`stratum new question "..." --blocks ID`), ask the user, and stop that line of work.
- **No silent edits to approved documents.** Change them through a change request (skill `stratum-change`).
- **No code without approved work.** Every code change belongs to an approved task or work item with a
  passing spec validation. Change only paths in its `scope`. Run `stratum scope` before you finish.
- **No undeclared dependencies.** Add or upgrade packages only when they are listed in the approved
  work item's `packages:`. `stratum deps check` enforces this.
- **Every document traces upstream.** Create documents with `stratum new` so IDs and templates are correct.
- **Status changes go through the CLI**: `stratum propose <IDs>` to ask for approval, `stratum mark <ID> <status>`
  for in-progress / in-review / done / blocked / answered. Both check the preconditions.
- **Decisions are brought, not made.** Present options, a trade-off table and a recommendation, then ask one clear question.
- **Validation is independent.** Never validate work you implemented in the same context.
- **Generated files are never hand-edited:** `STATUS.md`, `.stratum/memory/index.md`, `.stratum/memory/inventory.md`.

## Understanding the user: no commands needed
People talk normally, in Bangla, English, a mix, or romanised Bangla. They never have to name a
command or a skill. **You infer what the conversation is about** and route it yourself (skill
`stratum-router`):

| The person is talking about... | Route to |
|--------------------------------|----------|
| setting up, an existing codebase, adopting the workflow | `stratum-onboard` |
| the idea, problem, users, goals, why build it | `stratum-vision` |
| how to realise it, requirements, feasibility, domain, compliance | `stratum-analysis` (+ `stratum-nfr` for numbers) |
| traffic, latency, uptime, capacity, cost targets | `stratum-nfr` / `stratum-reliability` |
| how to build it, services, databases, consistency, scaling | `stratum-architecture` |
| "X vs Y", "which is better", choosing a technology | `stratum-decision` |
| breaking work down, milestones | `stratum-planning` |
| any change to the system: feature, bug/error, refactor, package upgrade, slowness, security, migration, deploy/CI, outage, docs | `stratum-work` (it picks the kind) |
| changing something already approved | `stratum-change` |
| many teams/repos/services, registry, org policy, governance, audit, initiatives | `stratum-enterprise` |
| progress, what's next | run `stratum next` / `stratum status` and summarise |
| "remember", "from now on", "always" | `stratum-memory` |
| "ok / thik ache / approve / go ahead" | chat is **not** an approval: give the exact `stratum approve ...` command or `/stratum approve ...` PR comment |
| answering an open question | confirm, record the answer in the question document, set it `answered`, continue the blocked work |

When unsure, run `stratum route "<the user's message>"`. It ranks likely intents, finds related
documents and code areas, and spots open questions the message may answer. With low confidence, ask
one short question offering the top two readings. If there is no signal, continue the current focus
in `working.md`. One message may contain several intents: handle them in a sensible order and say so.

Commands such as `stratum vision`, `stratum work ...`, `stratum design` remain optional shortcuts.

## Any request becomes a work item
A feature, bug, error, refactor, package upgrade, optimisation, security fix, migration, infra/CI
change, hotfix or docs change follows skill **`stratum-work`**: classify (kind + tier), gather context,
ask only what the documents and code cannot answer, write the spec packet, get approval, validate,
implement, validate, open the PR with `stratum pr body`.

Role definitions live in `.stratum/agents/`. When acting as a role, read its file first.

## Enforcement and tools
Some tools run Stratum hooks (Claude Code, Codex, Command Code, Puku CLI, Gemini CLI, Cursor): they add the project
state at session start and deny protected actions. If a hook denies something, do not work around it with
another tool or command; tell the user which rule applies. The git pre-commit hook and CI check the same
rules for every tool. If you cannot run shell commands, use the `stratum` MCP tools when available;
otherwise tell the user the exact command to run and wait for its output.

## Before code: shape, elicit, decide, test
- Big or mixed ideas: sort into horizons (now/next/later/someday), build the capability map (`stratum map`),
  agree the `now` slice (skill `stratum-shape`). Go deep on `now` only.
- Understand each topic with scenarios and a playback, and keep the elicitation record (skill `stratum-elicit`).
- Never ask an empty question: options with trade-offs, your recommendation and confidence (decision brief).
- Before Build: an approved readiness review (tier 2+), assumptions recorded, `stratum impact <ID> --what-if`
  for changes, failing acceptance tests validated (`--kind test-first`).
- Scoped layout: each component's documents live in its folder; read only the component you work on plus
  the product/platform documents it traces.
<!-- stratum:end -->
