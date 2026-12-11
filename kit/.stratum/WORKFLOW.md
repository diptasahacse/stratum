# The Stratum workflow

Stratum is a documentation-first, approval-gated workflow for building and evolving large systems
with AI agents. It works with any AI tool: the rules live in plain Markdown, and enforcement lives in a
standard-library Python CLI (`.stratum/bin/stratum.py`) and in git/CI. No agent is trusted to
"remember" the rules. The CLI and CI check them.

```
 Vision ──► Analysis ──► Architecture ──► Planning ──► Implementation
   ▲            ▲              ▲              ▲               │
   └────────────┴──── change requests (CR) ───┴───────────────┘

 Any request (feature, bug, upgrade, optimisation, ...) ──► work item (WI) ──► PR
```

## 1. Principles

1. **Documents are the source of truth.** Code is derived from approved documents, never the reverse.
2. **Nothing is guessed.** Missing information becomes a question (`Q-xxxx`), and work that depends on it stops.
3. **Agents propose, humans decide.** Every decision is presented as options, trade-offs and a
   recommendation. Only a human approves, in a terminal (`stratum approve`) or on a PR (`/stratum approve`).
4. **Every artefact explains why it exists.** Each document traces to its upstream documents, and
   `stratum trace` walks from any work item back to the vision.
5. **Approved means frozen.** A content hash is recorded at approval. Any later edit makes the
   approval stale, and lint fails. Changes go through change requests.
6. **Process is proportional.** Tiers 0-3 and work kinds decide how much process a change needs.
7. **Generated views are never hand-edited** (`STATUS.md`, `.stratum/memory/index.md`, `inventory.md`).

## 2. Layers

| # | Layer | Purpose | Main document types | Skill |
|---|-------|---------|---------------------|-------|
| 0 | Governance | Rules of the project | constitution (CON) | stratum-onboard |
| 1 | Vision | Why, for whom, what success means | vision (VIS), goal (GOAL), persona (PER) | stratum-vision |
| 2 | Analysis | How the vision becomes real; exactly what is required | analysis (ANA), capability (CAP), requirement (FR), nfr (NFR), risk (RISK) | stratum-analysis, stratum-nfr |
| 3 | Architecture | How the system is built, and why | architecture (ARC), adr (ADR), service (SVC), slo (SLO) | stratum-architecture, stratum-decision, stratum-reliability |
| 4 | Planning | Exact, verifiable units of work | work item (WI), task (TASK) | stratum-planning, stratum-work |
| 5 | Implementation | Code that satisfies approved work, independently validated | validation (VAL) | stratum-implement, stratum-validate |
| - | Cross-cutting | Unknowns and changes | question (Q), change (CR) | stratum-change |

### Traceability rules (enforced by `stratum lint`)

| Type | Must trace to at least one of |
|------|-------------------------------|
| goal, persona | vision |
| analysis | vision, goal, capability, requirement, nfr, service, work |
| capability | goal |
| requirement (FR) | capability |
| nfr | vision, goal, capability |
| architecture | requirement, nfr, capability, adr |
| adr | goal, capability, requirement, nfr, analysis, architecture, change, work |
| service | capability **and** adr |
| slo | nfr **and** service |
| task | (requirement, nfr, change or work) **and** (service, adr, architecture or work) |
| work | depends on its kind (section 7) |

Documents reverse-engineered from existing code carry `origin: retroactive`. For them a missing
trace is a warning, so an existing project can document what exists first.

### Gates

- `gates.mode = "local"` (default): a document can be approved once its own upstream is approved.
  Work moves slice by slice.
- `gates.mode = "global"`: each layer is a milestone. Check `stratum gate N` before layer N+1.

Exit criteria checked by `stratum gate`:

- **0**: approved constitution.
- **1**: approved vision, goals and personas.
- **2**: approved capabilities, FRs and NFRs. Domain, feasibility and capacity analyses are approved,
  every required NFR category is covered, and every must-have FR is approved.
- **3**: approved overview, data and security views, ADRs and services. Every capability has a
  service, every service has an SLO, and every NFR is addressed.
- **4**: every must-have FR has approved work.
- **5**: all work is done.

## 3. Document model

Every document is Markdown with a **flat** YAML frontmatter that any language can parse:

```yaml
---
id: FR-0012                 # PREFIX-NNNN, optionally NAMESPACE-PREFIX-NNNN
type: requirement
title: "Customer can pay with a saved card"
status: draft
version: 1.0.0
owner: payments-team
priority: must
traces: [CAP-0003]          # why this exists
summary: "One line agents read in the index."
---
```

Create documents with `stratum new <type> "<title>" --traces A,B [--kind K]`. It picks the next ID and the right template.

### Statuses

| Types | Lifecycle |
|-------|-----------|
| most | draft → proposed → **approved** → superseded / deprecated (or rejected) |
| work, task | draft → proposed → **approved** → in-progress → in-review → done (or blocked / cancelled) |
| change | draft → proposed → **approved** → implemented (or rejected) |
| question | open → answered → closed |
| risk | open → mitigating → accepted / closed |
| validation | pending → final (verdict pass / fail) |

Agents may set `draft`, `proposed`, and, for work and tasks, `in-progress`, `in-review`, `done`
and `blocked`. The CLI rejects `in-progress` without a passing spec validation and `done` without a
passing code validation.

## 4. Approval

1. The agent finishes a draft, runs `stratum check <ID>` and fixes every problem.
2. The agent sets `status: proposed` and gives the human a **decision brief**: what it says, the
   trade-offs, the risks, and what approval unlocks.
3. The human approves through one of the configured channels (`[approval] channels`):
   - **terminal**: `stratum approve ID [ID...] [--packet]`, which needs an interactive TTY.
   - **pr**: a comment `/stratum approve ID [--packet]` on the pull request. The `stratum-approve`
     GitHub workflow checks the commenter's write access and the `[approval.approvers]` list, runs
     the CLI from the trusted base branch, and commits the record (`by` = GitHub login).
4. `--packet` approves a work item together with every proposed document in its packet (new FRs,
   ADRs, child tasks), upstream first.
5. Each approval appends `{id, hash, by, at, channel}` to `.stratum/approvals.jsonl`. The log is append-only.
   CI runs `lint --base origin/main` to check it. Any later edit to an approved document makes it `APPROVAL_STALE`.

Enterprise hardening: protect `docs/**`, `.stratum/approvals.jsonl` and `.stratum/config.toml` with
CODEOWNERS and required reviews (`.stratum/adapters/CODEOWNERS.example`). Approvals are trustworthy
once merged to a protected branch.

## 5. Discussion protocol

For every decision point:

1. **Frame**: one sentence on the decision and why it matters now.
2. **Drivers**: the FR/NFR IDs it must satisfy.
3. **Options**: at least two, usually three, including "defer" when that is realistic.
4. **Trade-off table**: the same criteria for every option.
5. **Recommendation**: which option, why, and what would change your mind.
6. **Ask**: one clear question. Wait.

Language: follow `[language]`. With `discussion = "mirror"`, use the user's own mix of Bangla,
English, or romanised Bangla. Documents use the `documents` language, and technical terms stay in English.

## 6. Session protocol

Start: `stratum next` → memory files (`working`, `foundation`, `preferences`) → `index.md` → only the needed documents → the skill.
End: update `working.md` → propose memory/preferences → `stratum lint` → `stratum status`.

## 7. Work items: any request → PR

Every change request from a person becomes a **work item** (`WI`), whatever its size. Skill: `stratum-work`.

```
intake → classify (kind + tier) → context (index, `stratum owner`) → clarify (only unknowns)
→ spec packet → checkpoint 1: approval → spec validation → implement → code validation
→ `stratum pr body` → checkpoint 2: human review & merge
```

Tier 0-1 work items are executed directly, with `scope` and acceptance criteria on the item itself.
Tier 2-3 items get child tasks. Checkpoint 1 can happen on the PR itself (draft PR with documents only).

| Kind | Before code | Evidence the validator demands | Default tier / checkpoints |
|------|-------------|-------------------------------|----------------------------|
| feature | FRs + acceptance criteria, ADR if architecture changes | a test per acceptance criterion | 2 / 2 |
| bugfix | reproduction, root cause, violated FR/behaviour | regression test failed before, passes after | 1 / 1 |
| improvement | "behaviour preserved" statement | old tests unchanged and passing, characterization tests | 1 / 1 |
| dependency | packages old→new, changelog, CVE, licence, rollback; `major: true` needs an ADR | build + tests, lockfile, `deps check` | 1 / 1 |
| performance | measured baseline + target from an NFR/SLO | before/after with the same method | 2 / 1 |
| security | vulnerability, severity, fix approach | exploit test fails after the fix, scan clean | 1 / 1 |
| migration | plan, rollback, backup, dry run | dry-run output, rollback rehearsed | 2 / 2 |
| infra | change, environments, rollback | plan/apply output | 1 / 1 |
| hotfix | incident + smallest fix; **postmortem due** in N days | regression test; approved postmortem by `postmortem_due` | 1 / 1 |
| docs | — | lint | 0 / 1 |

Kinds are data (`[work.kinds.<kind>]` in config + `templates/work-<kind>.md`), so an organisation
can tune them or add its own.

Branch names come from `stratum pr branch WI-x` (`{kind}/{id}-{slug}`). CI reads the ID from the branch
name to run `scope` and `deps check`. `stratum pr body WI-x` writes the PR description: request,
traceability, documents and approvals, kind-specific evidence, validations, scope and dependency checks.

## 8. Implementation (no guessing)

1. Only approved work is implemented. A validator in a fresh context runs the spec validation first.
2. The implementer reads the work item, its traces and contracts. It works test-first, stays inside `scope`,
   and adds or upgrades only declared `packages`.
3. Any ambiguity: question that `blocks` the item → status `blocked` → stop. Any spec defect: change request.
4. `in-review` → a validator (not the assignee) runs the code validation with evidence → `done`.

## 9. Change management

`stratum impact ID` → `stratum new change "..." --affects IDs` → approve CR → update or replace the
documents (ADRs are superseded: `stratum supersede OLD NEW`) → re-approve → CR `implemented`.

## 10. Existing projects (brownfield adoption)

| Phase | What happens |
|-------|--------------|
| 0 Install | `install.py <repo>`: `.stratum/`, AGENTS.md block (existing content kept), CI in `warn` mode. No code touched. |
| 1 Bootstrap | `stratum scan` → `inventory.md`; agent writes as-is docs (`origin: retroactive`): architecture overview, a service doc per deployable with `code_paths`, retroactive ADRs, glossary, foundation memory. Human approves in batches. |
| 2 Work flow | Every new request goes through `stratum-work`. Areas get deeper docs when they are touched ("document on touch"). |
| 3 Enforce | `[ci] mode = "enforce"`, CODEOWNERS, PR-comment approvals, scope and deps checks block merges. |
| 4 Full | NFR/SLO coverage for critical services; gates used for new products. |

`STATUS.md → Adoption coverage` measures progress: share of source files mapped to service `code_paths`,
services with SLOs, and retroactive documents approved.

## 11. Memory

| File | What | Who writes |
|------|------|-----------|
| `memory/foundation.md` | stable facts every session needs, each with `[src: ID]` (lint-checked) | agent proposes, human confirms |
| `memory/preferences.md` | how this user/team likes to work | agent proposes, human confirms |
| `memory/working.md` | current focus, open threads, next steps | agent, every session |
| `memory/glossary.md` | ubiquitous language | agent from the approved domain analysis |
| `memory/index.md` | catalogue of all documents | `stratum index` |
| `memory/inventory.md` | repository facts for onboarding | `stratum scan` |

Documents always win over memory.

## 12. Enterprise scale (many teams, repositories and services)

Skill: `stratum-enterprise`. The building blocks:

| Need | Mechanism |
|------|-----------|
| Org-wide rules, one place | registry repository with `config/org.toml`; repositories `extends = ["registry:config/org.toml"]`; `[policy] locked` keys cannot be weakened (`POLICY_OVERRIDE`) |
| Globally unique IDs, parallel teams | `require_namespace = true` (PAY-FR-0001); `stratum renumber --fix-duplicates` after merges; approval log merges with `merge=union`; generated files not committed (`commit_generated = false`) |
| Cross-repo traceability | each repository publishes `stratum publish`; the registry builds `registry.json` (`stratum registry build`); traces to other repositories resolve through it |
| Service catalog and dependencies | service `provides` / `consumes` / `contracts` / `code_paths`; `stratum graph`, `stratum impact` (includes other repositories), `stratum catalog export` (Backstage) |
| Safe API/event evolution | `stratum contracts check`: breaking changes need `breaking_change: true` and an approved CR agreed with the consumers |
| Risk-based approvals | `[approval] groups`, `rules` (match → groups, quorum, `min_proposed_days`), `separation_of_duties`, `delegations`, `sla_days`; `stratum propose` starts the clock |
| Platform decisions and exceptions | enterprise ADRs (`level: enterprise`); deviations declare `exception_to` and route to the ARB |
| Executable architecture | `[fitness] checks` (command per ADR) → `stratum fitness run` in CI; tech radar (`adopt/trial/assess/hold`) enforced by `deps check` |
| Production feedback | `stratum slo import` from monitoring; exhausted error budget → feature work frozen (`BUDGET_FREEZE`) |
| Cross-repo epics | `initiative` (INIT) in the registry with `children`; `stratum initiative status` |
| Compliance evidence | `stratum audit export` (approvals, hashes, validations, PRs) |
| Measuring humans + agents | `stratum metrics`: approval lead time, cycle time, first-pass validation, rework, escaped defects |
| Huge document sets | hierarchical index (`[index] max_rows`), `stratum search`, `--domain` filters, MCP server (`stratum mcp`) |
| Upgrading many repositories | `install.py --upgrade`, `scripts/fleet-upgrade.sh` |

## 13. CLI reference

| Command | Who | Purpose |
|---------|-----|---------|
| `next` | all | what to do now (+ autonomy and language settings) |
| `new TYPE "title" [--kind K] [--traces ...] [--request "..."]` | agent | create a document |
| `check ID` | agent | ready for approval? |
| `lint [--base REF] [--ci]` | agent/CI | every invariant |
| `status [--check] [--ci]` | agent/CI | regenerate STATUS.md |
| `gate [N]` | all | layer exit criteria |
| `trace ID` / `impact ID` / `show ID` | all | navigate the graph |
| `owner PATH...` | agent | which service/decisions govern these files |
| `scan` | agent | repository inventory for onboarding |
| `validation ID --kind spec/code` | validator | start a validation report |
| `scope [ID] [--base REF]` | implementer/CI | changed files inside scope? |
| `deps check [--item ID] [--base REF]` | implementer/CI | only declared packages changed? |
| `pr body/title/branch ID` | agent | PR description, title, branch name |
| `index` / `sync` | agent | regenerate index / re-wire the enabled tools |
| `tools list/detect/add/remove/custom` | all | which AI tools are wired; wire or unwire one; a tool Stratum does not know |
| `mcp-config [--format F] [--absolute]` | all | MCP server snippet for any MCP-capable tool |
| `prompt` | all | bootstrap prompt (rules + current state) for chat-only tools |
| `doctor` | all | check the installation: engine, git hook, CI, CODEOWNERS, every wired tool |
| `hook EVENT --agent TOOL` | tools | agent-side hooks: session context, prompt routing, guard |
| `propose IDs` / `mark ID STATUS` | agent | ask for approval / checked status transitions |
| `route "message"` | agent | infer intent, related documents, code areas |
| `search "words" [--domain D]` | agent | full-text search (local + registry) |
| `renumber OLD NEW` / `renumber --fix-duplicates` | agent | change IDs safely |
| `publish` / `registry init/build` | CI / platform team | federation |
| `graph [SVC/api]` / `catalog export` | all | dependencies, Backstage catalog |
| `contracts check` / `fitness run` | CI | contract and architecture rules |
| `slo import FILE` | CI / SRE | SLO actuals, error-budget freeze |
| `initiative status ID` / `audit export` / `metrics` | all | progress, evidence, measurement |
| `mcp` | tools | the agent-safe commands over MCP (stdio) |
| `approve` / `reject` / `supersede` | **human only** | decisions |

## 14. Any AI tool

Stratum is tool-independent by construction: the contract is `AGENTS.md`, the process lives in files, and the
rules are enforced by git and CI. Each tool gets the best wiring it documents (`stratum tools list`):

| Layer | What | Works with |
|---|---|---|
| Contract | `AGENTS.md` (+ pointer files such as `CLAUDE.md`, `.github/copilot-instructions.md`, Gemini `context.fileName`) | every agent |
| Skills | `.agents/skills/` (+ `.claude/skills/`, `.kiro/skills/`) | every skills-capable agent |
| Roles | subagents in `.claude/agents/`, `.codex/agents/`, `.commandcode/agents/`, `.puku-cli/agents/`, `.github/agents/` | tools with subagents |
| Tools | `stratum mcp` (MCP server) | every MCP client |
| Agent-side guard | `stratum hook` in `.claude/settings.json`, `.codex/hooks.json`, `.commandcode/settings.json`, `.puku-cli/settings.json`, `.gemini/settings.json`, `.cursor/hooks.json` | tools with hooks |
| Backstop | git pre-commit hook + CI | every tool and every human |

In-tool packages: the Stratum plugin (Claude Code, Codex, Copilot CLI), the Gemini CLI extension and the
`stratum-setup` skill install Stratum into a repository from inside the tool. A tool Stratum does not know:
`stratum tools custom`, `stratum mcp-config --absolute`, or `stratum prompt` for chat-only tools.

## 15. Scoped layout, lifecycle and shaping (0.5)
- **Layout** (`[layout] mode`): `scoped` puts each component's documents in
  `docs/domains/<domain>/components/<component>/` (or `docs/components/<component>/`), product-wide documents in
  `docs/product/`, shared decisions in `docs/platform/`. Create with `--component`, `--module`, `--domain` or
  `--platform`; work tracing a component's document is placed there automatically. `stratum migrate layout` moves a
  `by-type` project (IDs and approvals unchanged). `stratum codeowners` derives CODEOWNERS from owners.
- **Lifecycle**: 16 stages in 5 phases (`stratum lifecycle [--component X]`); the layers stay the gates.
- **Horizons**: capabilities, goals and requirements carry `horizon: now|next|later|someday`. Only `now` is
  specified in depth; `next`/`later` need runway in an ADR (`runway: [CAP-..]` or a trace). `stratum map`.
- **Elicitation**: scenarios (normal, edge, failure, abuse, scale, legal, future), decision briefs (Options +
  Recommendation), a playback, and an `ELC` record. Skills `stratum-shape`, `stratum-elicit`.
- **Before Build**: assumptions (`ASM`), `stratum impact <ID> --what-if`, an approved readiness review (`RDY`) for
  tier 2+, a test plan (`TPL`), and a passing `test-first` validation. Unknowns become `--kind spike`.
- **Quality rules** (`[quality]`): `test_first`, `readiness`, `ambiguity`, `decision_briefs`, `runway` are
  `warn` by default; set `error` to enforce. Waivers (`WVR`) need `expires:`; breaking contracts need the
  consumers' owners' approvals.

