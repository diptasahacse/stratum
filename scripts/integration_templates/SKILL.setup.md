---
name: stratum-setup
description: Install, upgrade or check the Stratum workflow (documentation-first, human-approved, agentic SDLC for enterprise-scale software) in the current repository, for any AI coding tool. Use when the user asks to set up, install, adopt, enable, upgrade or repair Stratum - in English, Bangla or romanised Bangla ("Stratum setup koro", "ei repo te Stratum lagao") - or wants this workflow in a repository that has no .stratum/ folder.
---

# Stratum setup (any tool, any repository)

This skill installs Stratum {{VERSION}}. Its installer ships inside this skill's folder:
`installer/install.py` (Python 3.9+, standard library only) with the kit in `installer/kit.zip`.
Below, `SKILL_DIR` is the folder that contains this SKILL.md (your tool shows its path when it loads the skill).

Talk to the user in their own language mix. Never install, upgrade or change hooks/CI without their yes.

## 1. Look before acting
- Find the repository root (`git rev-parse --show-toplevel`, else the current folder) - call it REPO.
- Find Python 3.9+: try `python3 --version`, then `python --version`, then `py -3 --version` (Windows).
  Use the first that works as PY. If none works, stop and tell the user to install Python 3.9+.
- If `REPO/.stratum/` exists, go to step 4 (upgrade or repair). Otherwise continue.

## 2. Preview and ask
Run: `PY "SKILL_DIR/installer/install.py" "REPO" --dry-run --tools TOOLS`

Choose TOOLS:
- `auto` detects the tools this repository and machine use (recommended), or list them explicitly:
  `claude`, `codex`, `commandcode`, `puku`, `gemini`, `cursor`, `copilot`, `opencode`, `kiro`, `windsurf`, `cline`, `aider`.
- You are running inside the **Stratum Claude Code plugin**? Add `claude-plugin` (the plugin already supplies
  skills, subagents and hooks, so `claude` is skipped). Inside the **Stratum Gemini CLI extension**? Add `gemini-extension`.
- Any other agent that reads AGENTS.md is covered by the always-present `agents`.

Show the user the plan in a few lines: which files are created or changed (no source code is touched), which
tools get wired. Offer the two optional safety nets and explain them in one line each:
- `--hooks`: a git pre-commit hook that checks every commit, whatever AI tool or human made it.
- `--ci github` or `--ci gitlab`: pull-request checks (warn mode at first) and PR-comment approvals.
Ask one clear question: install with these options?

## 3. Install
After a yes: `PY "SKILL_DIR/installer/install.py" "REPO" --tools TOOLS [--hooks] [--ci github|gitlab]`
Then run `PY .stratum/bin/stratum.py doctor` in REPO and summarise: what is wired, any warnings, what each
warning means. Then hand over to onboarding (skill `stratum-onboard`, also in `.agents/skills/`): the draft
constitution `CON-0001` needs the human's approval - give them the exact command
`PY .stratum/bin/stratum.py approve CON-0001` (run by them in a terminal), never run it yourself.

## 4. Upgrade or repair (REPO/.stratum exists)
- Compare versions: `PY .stratum/bin/stratum.py --version` vs {{VERSION}} (this skill).
- Older: preview with `PY "SKILL_DIR/installer/install.py" "REPO" --upgrade --dry-run`, ask, then
  `PY "SKILL_DIR/installer/install.py" "REPO" --upgrade`. Config, memory, approvals and documents are never touched.
- Same version: run `PY .stratum/bin/stratum.py doctor` and fix what it reports (`stratum sync` re-wires tools;
  `stratum tools add <id>` wires one more tool). Ask before adding hooks or CI.
- Newer than this skill: tell the user to update the skill/plugin; change nothing.

## 5. Tool this skill does not know?
`PY .stratum/bin/stratum.py tools list` shows every supported tool. For anything else:
- it reads AGENTS.md: nothing more is needed;
- it reads another instructions file or skills folder: `stratum tools custom <name> --instructions FILE --skills DIR`;
- it speaks MCP: `stratum mcp-config --absolute` prints the server entry to paste into its settings;
- it is chat-only: `stratum prompt` prints a bootstrap prompt to paste at the start of a conversation.

## Rules
- This skill only installs, upgrades and checks. It never approves documents, never edits
  `.stratum/approvals.jsonl`, never edits source code.
- If a step fails, show the exact error and stop; do not improvise another way to install.
