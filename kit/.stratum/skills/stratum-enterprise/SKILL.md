---
name: stratum-enterprise
description: Run Stratum across a large organisation - hundreds of repositories and teams, thousands of services - with a registry repository, org-wide policy inheritance, ID namespaces, cross-repo traces and impact, service catalog and dependency graph, contract governance, risk-based approvals (groups, quorum, separation of duties, RFC periods), tech radar, fitness functions, SLO error-budget freezes, cross-repo initiatives, audit evidence and fleet upgrades. Use when the conversation is about scale, many teams/services/repos, governance, compliance or org-wide rollout.
---

# Stratum at enterprise scale

## Topology
```
stratum-registry (one repo)                      service repos (hundreds)
  docs/        enterprise vision, domains,         .stratum/config.toml
               platform ADRs, initiatives            extends = ["registry:config/org.toml"]
  config/org.toml   org policy (locked keys)         [project] namespace = "PAY"
  tech-radar.toml   adopt/trial/assess/hold          [federation] registry_path = "../stratum-registry"
  catalog/<NS>.json published by each repo's CI   docs/  service-level documents
  registry.json, CATALOG.md, DEPENDENCIES.md       code
```

## Setting it up (run with the platform/architecture team)
1. Create the registry: a new repository → `install.py <registry>` → `stratum registry init`. Put the
   enterprise vision, domain map, platform ADRs (`level: enterprise`) and initiatives there.
2. Write `config/org.toml` (template in `.stratum/templates/org.toml`):
   - `[policy] locked`: keys repositories cannot weaken (lint: `POLICY_OVERRIDE`).
   - `require_namespace = true`: one namespace per repository/team (PAY-, CAT-...). This makes IDs
     globally unique, and `stratum renumber --fix-duplicates` repairs collisions after merges.
   - `commit_generated = false`: STATUS.md and indexes are built by CI, never merge-conflicted.
   - approval `groups`, `rules` (match type/kind/level/domain/tier_min/exception → groups, quorum,
     `min_proposed_days` comment period), `separation_of_duties`, `delegations`, `sla_days`, `channels = ["pr"]`.
   - radar file, contract checkers (oasdiff, buf, asyncapi diff), CI mode `enforce`.
3. Each service repository: `install.py --ci github` → set `extends`, `namespace`, `[federation] registry_path`.
   CI publishes its catalog to the registry on merge (`publish` job), and the registry rebuilds `registry.json`.
4. Onboard repositories domain by domain (skill `stratum-onboard`). Start with the services that change
   most often (`git log --since=6.months --name-only | sort | uniq -c | sort -rn`) and the
   revenue-critical ones. Track progress with adoption coverage per repository and in CATALOG.md.

## Daily use at scale
- **Find before you read**: `stratum search "<words>"` (BM25 over local and registry documents),
  `stratum owner <path>`, and the per-domain indexes in `.stratum/memory/index/`. Never load everything.
- **Cross-repo traces**: trace org documents by ID (`ORG-ADR-0004`, `ORG-INIT-0002`). They resolve through `registry.json`.
- **Impact**: `stratum impact <ID>` includes documents in other repositories and the consumers of a service's APIs.
  `stratum graph <SVC-ID | api:name>` shows providers and consumers.
- **Contracts**: every service lists `provides`, `consumes` and `contracts` (OpenAPI/AsyncAPI/proto files).
  `stratum contracts check` blocks breaking changes unless the work item has `breaking_change: true` and an
  approved CR agreed with the consumers. Roll out with expand → migrate consumers → contract.
- **Platform decisions**: a service ADR that deviates from an enterprise ADR declares `exception_to: [ORG-ADR-x]`.
  The approval rule for exceptions routes it to the ARB.
- **Approvals**: use `stratum propose`. Rules decide who approves and how many approvals are needed; STATUS shows
  `approvals 1/2`, age, and SLA breaches. Approval happens on PRs (`/stratum approve`). The approval log uses union merge.
- **Tech radar**: new packages in `hold` are rejected. `assess`/`trial` packages need an approved ADR in the work item.
- **Fitness functions**: `[fitness] checks` map executable architecture rules to ADRs (`stratum fitness run` in CI).
- **Reliability loop**: monitoring exports SLO actuals → `stratum slo import`. An exhausted error budget freezes
  feature work for that service (`BUDGET_FREEZE`), and reliability/bugfix work continues.
- **Initiatives**: an epic across repositories is an `initiative` (INIT) in the registry. Each repo's work items
  trace it, `children` lists them, and `stratum initiative status` / DEPENDENCIES.md show progress.
- **Audit**: `stratum audit export --since <date>` produces approval and validation evidence (SOC 2 / ISO 27001).
- **Metrics**: `stratum metrics` gives approval lead time, cycle time, first-pass validation rates, rework and
  escaped defects (set `caused_by` on bugfix/hotfix work items).
- **Agents in parallel**: give every agent its own branch named after its work item, and let CI enforce scope,
  dependencies, contracts and approvals. Optionally expose the CLI to MCP-capable tools with `stratum mcp`.
- **Fleet upgrades**: `scripts/fleet-upgrade.sh repos.txt` opens an upgrade PR per repository.

## What Stratum does not replace
Platform engineering (CI/CD, observability, service mesh, IaC), SRE practice and team topology. Stratum keeps
decisions, traceability and approvals consistent across them so that many humans and agents can change a very
large system safely.
