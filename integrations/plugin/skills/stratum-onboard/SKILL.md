---
name: stratum-onboard
description: Set up Stratum in a repository - the constitution, the user's working preferences and, for an existing codebase, brownfield adoption (scan, as-is documents, retroactive ADRs, service code_paths). Use when the user says "stratum onboard", installs Stratum, or starts using it on an existing project.
---

# Stratum onboarding

Goal: the project is governed (approved constitution), the agent knows how this user works, and for
an existing codebase there is an approved as-is map of what already exists. Nothing in this map is
guessed: every statement comes from the code, the user, or an existing document.

## Step 1: check the installation
1. `stratum next` and `stratum lint`. If `.stratum/` is missing, tell the user to run `install.py`.
2. Read `.stratum/config.toml` → `[language]`, `[autonomy]`, `[ci]`. Tell the user in two lines what
   they currently mean, for example "CI is in warn mode: nothing blocks yet".

## Step 2: working preferences (5 questions max, one message)
Ask, in the user's language mix:
1. Which language for our discussion, and which for documents? (default: mirror / English)
2. Who approves what (product, architecture, tasks)? Is approval by terminal, by PR comment, or both?
3. How much autonomy for implementation and opening PRs? (`act` / `propose` / `ask`)
4. Decision style: how many options, how much detail, trade-off tables or prose?
5. Is this a new product (greenfield) or an existing codebase (brownfield)?

Write the answers: settings into `config.toml` (show the diff and ask before saving), style into
`.stratum/memory/preferences.md` under **Proposed**. The user confirms before an entry moves to **Confirmed**.

## Step 3: constitution
1. Open `docs/00-governance/CON-0001-*.md`. Replace every placeholder with the user's answers.
   Ask about anything you cannot fill: approvers, engineering standards, compliance baseline.
2. `stratum check CON-0001` → `status: proposed` → decision brief → the human approves.

## Step 4a: greenfield
Hand over to `stratum-vision`.

## Step 4b: brownfield (existing codebase)
Adopt in phases (WORKFLOW.md §10). Do not try to document everything at once.

1. **Inventory**: `stratum scan` → read `.stratum/memory/inventory.md`.
2. **As-is architecture**: `stratum new architecture "As-is system overview" --kind overview`. Set
   `origin: retroactive` in the frontmatter. Describe only what you can verify in code/config/CI. Each
   claim names its evidence (file path). Unknowns become questions to the user.
3. **Services**: one `stratum new service "<name>"` per candidate root in the inventory, with
   `origin: retroactive` and real `code_paths` globs. Read the code for responsibility, data stores,
   interfaces (routes, events), dependencies and failure handling. Leave sections you cannot verify
   as questions, never as invented text.
4. **Retroactive ADRs**: for each major existing choice (language, framework, datastore, messaging,
   hosting, auth), `stratum new adr "<choice> (recorded retroactively)"` with `origin: retroactive`.
   Context = what the code shows. Ask the user why it was chosen; record "reason unknown" if nobody knows.
5. **Capabilities and glossary**: draft a capability map from routes, modules and domain names, and fill
   `.stratum/memory/glossary.md`.
6. **Foundation memory**: propose 10-30 facts with `[src: ID]`.
7. **Batch approval**: set the batch to `proposed` and give one decision brief per area. The human
   approves, e.g. `stratum approve ARC-0001 SVC-0001 SVC-0002 ADR-0001`. Retroactive documents can be
   approved with open questions recorded in them, so state clearly what is still unknown.
8. Report adoption coverage from `stratum status`, and recommend the next phase: every new request
   goes through `stratum-work` ("document on touch"), then `[ci] mode = "enforce"` when the team is ready.

## Done when
- CON-0001 approved; preferences recorded; `working.md` says what is next.
- Brownfield: as-is overview and service documents approved for at least the areas being changed
  next, and adoption coverage reported.
