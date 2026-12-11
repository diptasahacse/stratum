# Stratum

**Documentation-first, approval-gated agentic development for enterprise-scale systems, with any AI tool.**

Stratum turns AI coding agents into a disciplined engineering organisation:

- **Vision → analysis → architecture → planning → implementation**, every step written down,
  versioned, traceable to its reason, and approved by a human before it counts.
- **Any request becomes a pull request** (feature, bug, refactor, package upgrade, optimisation,
  security fix, migration, infra change, hotfix, docs), with the right process for each kind.
- **No guessing.** Missing facts become questions. Code without an approved, independently validated
  spec is rejected by CI. Agents stay inside their scope and declared packages.
- **No commands to remember.** People talk normally (English, Bangla, or mixed), and the agent works out
  which part of the workflow the conversation belongs to.
- **Tool independent.** Rules are Markdown (`AGENTS.md` + Agent Skills). Enforcement is a single
  standard-library Python CLI plus git/CI. Each tool also gets its own features where it documents them:
  skills, subagents, an MCP server, guard and session hooks, and an in-tool plugin or extension. Claude Code,
  Codex, Command Code, Puku CLI, Gemini CLI, GitHub Copilot, Cursor, OpenCode, Kiro, Windsurf, Cline, Aider, Amp and
  any other AGENTS.md agent; unknown tools get a custom profile, an MCP snippet or a bootstrap prompt.
- **Built for scale.** A registry for hundreds of repositories, namespaced IDs, cross-repo traces and
  impact, a service catalog and dependency graph, contract checks, risk-based approvals (groups, quorum,
  separation of duties), tech radar, fitness functions, SLO error-budget freezes, initiatives, audit
  evidence and metrics.

## Install - pick the way that fits your tool

```text
# Claude Code (inside a session)            then say "set up Stratum here" in any repository
/plugin marketplace add diptasahacse/stratum
/plugin install stratum@stratum

# Codex / Copilot CLI
codex plugin marketplace add diptasahacse/stratum    && codex plugin add stratum@stratum
copilot plugin marketplace add diptasahacse/stratum  && copilot plugin install stratum@stratum

# Gemini CLI
gemini extensions install ./integrations/gemini

# Any tool with Agent Skills (Command Code, Puku CLI, Cursor, OpenCode, Windsurf, Kiro, ...)
python3 install.py --global-skill                    then say "set up Stratum here"

# Straight into a repository (scripts, CI, fleets) - preview first, nothing in your code is touched
python3 install.py /path/to/repo --dry-run
python3 install.py /path/to/repo --tools auto --ci github --hooks

# No clone needed
curl -fsSL https://raw.githubusercontent.com/diptasahacse/stratum/main/get-stratum.py | python3 - . --tools auto
```

Stratum is published at [github.com/diptasahacse/stratum](https://github.com/diptasahacse/stratum). Publishing a fork?
Run `python3 scripts/build_integrations.py --repo <owner>/<name>` to point the packages at it. Then, in the repository:

```bash
python3 .stratum/bin/stratum.py doctor       # is everything wired?
python3 .stratum/bin/stratum.py tools list   # which tools, which files
```

Open your AI tool and talk to it, for example "set this project up", "checkout page-e 500 error ashche",
"upgrade lodash", or "design the payment service". Approve what the agent proposes:

```bash
python3 .stratum/bin/stratum.py approve CON-0001        # terminal (needs a real TTY)
# or comment on the PR:  /stratum approve WI-0042 --packet
```

## How it works

```
 Vision ──► Analysis ──► Architecture ──► Planning ──► Implementation
   ▲            ▲              ▲              ▲               │
   └────────────┴──── change requests (CR) ───┴───────────────┘
 any request ─► work item (kind + tier) ─► approval ─► spec validation ─► code ─► code validation ─► PR
```

| Piece | Where | What it does |
|-------|-------|-------------|
| Rules | `AGENTS.md`, `.stratum/WORKFLOW.md`, `.stratum/skills/*/SKILL.md`, `.stratum/agents/*.md` | what every agent must do, per layer and per kind of work |
| Documents | `docs/` | Markdown + flat frontmatter: IDs, status, `traces` |
| Engine | `.stratum/bin/stratum.py` | lint, gates, approvals, scope/deps/contracts checks, STATUS.md, search, federation, metrics |
| Memory | `.stratum/memory/` | foundation facts (sourced), preferences, working state, generated indexes |
| Control | `.stratum/approvals.jsonl`, CI, CODEOWNERS | human approvals with content hashes; append-only; enforced in CI |

### New in 0.5

- **Component-scoped docs**: `docs/domains/<domain>/components/<component>/` holds everything about one component
  (requirements, decisions, contracts, tests, work, validations); `product/`, `platform/`, `governance/` hold the
  rest. `stratum migrate layout` moves an existing project; `stratum codeowners` derives CODEOWNERS.
- **16-stage lifecycle** (`stratum lifecycle`) with new document types: strategy, research, elicitation,
  assumption, release plan, domain, contract, UX flow, cross-component change, test plan, readiness, integration,
  release, runbook, incident, outcome, retro, waiver.
- **Shaping**: horizons (now/next/later/someday), `stratum map`, runway for later capabilities.
- **No guessing, by design**: scenarios of seven kinds, decision briefs with the agent's recommendation, a playback,
  and an elicitation record of how each topic was understood.
- **Before code**: assumptions, `stratum impact --what-if`, readiness reviews and test-first validation rounds.

## Repository layout

```
install.py                 install / upgrade Stratum in any repository (--dry-run, --tools auto, --global-skill)
get-stratum.py             one-line bootstrap: download + install.py
kit/.stratum/              what gets installed (engine, config, templates, skills, roles, adapters, memory)
integrations/plugin/       Claude Code plugin + Agent Plugins package (Codex, Copilot CLI)   (generated)
integrations/gemini/       Gemini CLI extension                                             (generated)
.claude-plugin/, .agents/plugins/   marketplaces for Claude Code / Copilot CLI and Codex     (generated)
scripts/build_integrations.py       builds the packages above from the kit (--check in CI)
docs-site/                 Next.js documentation site (npm install && npm run dev)
tests/                     end-to-end and enterprise test suites (standard library)
scripts/fleet-upgrade.sh   upgrade many repositories, one PR each
README.bn.md               বাংলা গাইড
```

## Documentation

- Full process: `kit/.stratum/WORKFLOW.md`
- Documentation site: `cd docs-site && npm install && npm run dev` → http://localhost:3000
- বাংলা গাইড: [README.bn.md](README.bn.md)

## Tests

```bash
python3 -m unittest discover -s tests          # engine, enterprise, tool integrations, packages
python3 scripts/build_integrations.py --check  # packages match the kit
```

## Requirements

Python 3.9+ (no packages), git. Node.js 20+ only for the documentation site.

## License

MIT
