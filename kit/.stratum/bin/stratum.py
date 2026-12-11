#!/usr/bin/env python3
"""
Stratum CLI - the enforcement engine of the Stratum agentic development workflow.

Tool-independent: any AI coding agent (Claude Code, Codex, Cursor, Copilot, Gemini CLI,
Windsurf, Aider, ...) or any human who can run a shell command can use it. Nothing here
depends on a specific AI tool. Pure Python standard library, Python 3.9+.

    python3 .stratum/bin/stratum.py [--root DIR] <command> [options]

Agent-safe commands : next, route, lint, status, gate, trace, impact, index, show, check, hash, new,
                      validation, scope, deps, pr, owner, scan, sync, init
Human-only commands : approve, reject, supersede
                      (terminal channel needs an interactive TTY; the PR channel runs only in CI)
"""
from __future__ import annotations

import argparse
import copy
import datetime as _dt
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

VERSION = "0.5.0"

# =====================================================================================
# Registry: layers, document types, statuses, required sections
# =====================================================================================

LAYERS = {0: "Governance", 1: "Vision", 2: "Analysis", 3: "Architecture", 4: "Planning", 5: "Implementation"}

LAYER_SKILL = {
    0: "stratum-onboard",
    1: "stratum-vision",
    2: "stratum-analysis + stratum-nfr",
    3: "stratum-architecture + stratum-decision + stratum-reliability",
    4: "stratum-planning (or stratum-work for a single piece of work)",
    5: "stratum-implement + stratum-validate",
}

# "requires" = list of groups. A non-draft document must trace to at least one existing
# document of every group. Work items take their groups from their kind (config).
TYPES = {
    "constitution": {"prefix": "CON", "layer": 0, "dir": "00-governance", "requires": []},
    "vision": {"prefix": "VIS", "layer": 1, "dir": "10-vision", "requires": []},
    "goal": {"prefix": "GOAL", "layer": 1, "dir": "10-vision/goals", "requires": [["vision"]]},
    "persona": {"prefix": "PER", "layer": 1, "dir": "10-vision/personas", "requires": [["vision"]]},
    "analysis": {"prefix": "ANA", "layer": 2, "dir": "20-analysis/studies",
                 "requires": [["vision", "goal", "capability", "requirement", "nfr", "service", "work"]]},
    "capability": {"prefix": "CAP", "layer": 2, "dir": "20-analysis/capabilities", "requires": [["goal"]]},
    "requirement": {"prefix": "FR", "layer": 2, "dir": "20-analysis/requirements", "requires": [["capability"]]},
    "nfr": {"prefix": "NFR", "layer": 2, "dir": "20-analysis/nfr", "requires": [["vision", "goal", "capability"]]},
    "risk": {"prefix": "RISK", "layer": 2, "dir": "20-analysis/risks", "requires": []},
    "architecture": {"prefix": "ARC", "layer": 3, "dir": "30-architecture/views",
                     "requires": [["requirement", "nfr", "capability", "adr"]]},
    "adr": {"prefix": "ADR", "layer": 3, "dir": "30-architecture/decisions",
            "requires": [["goal", "capability", "requirement", "nfr", "analysis", "architecture", "change", "work"]]},
    "service": {"prefix": "SVC", "layer": 3, "dir": "30-architecture/services", "requires": [["capability"], ["adr"]]},
    "slo": {"prefix": "SLO", "layer": 3, "dir": "30-architecture/reliability", "requires": [["nfr"], ["service"]]},
    "initiative": {"prefix": "INIT", "layer": 4, "dir": "40-delivery/initiatives",
                   "requires": [["vision", "goal", "capability", "requirement", "change", "adr"]]},
    "work": {"prefix": "WI", "layer": 4, "dir": "40-delivery/work", "requires": []},
    "task": {"prefix": "TASK", "layer": 4, "dir": "40-delivery/tasks",
             "requires": [["requirement", "nfr", "change", "work"], ["service", "adr", "architecture", "work"]]},
    "validation": {"prefix": "VAL", "layer": 5, "dir": "40-delivery/validations", "requires": []},
    "question": {"prefix": "Q", "layer": None, "dir": "questions", "requires": []},
    "change": {"prefix": "CR", "layer": None, "dir": "changes", "requires": []},
    # 0.5: the 16-stage lifecycle (product -> component -> run -> evolve) and shaping
    "strategy": {"prefix": "STRAT", "layer": 1, "dir": "10-vision/strategy", "requires": []},
    "research": {"prefix": "RES", "layer": 1, "dir": "10-vision/research", "requires": []},
    "elicitation": {"prefix": "ELC", "layer": 1, "dir": "10-vision/elicitation",
                    "requires": [["vision", "goal", "capability", "strategy", "requirement", "persona"]]},
    "assumption": {"prefix": "ASM", "layer": 2, "dir": "20-analysis/assumptions", "requires": []},
    "release-plan": {"prefix": "RPL", "layer": 2, "dir": "20-analysis/releases", "requires": [["capability", "goal"]]},
    "domain": {"prefix": "DOM", "layer": 3, "dir": "30-architecture/domains", "requires": []},
    "contract": {"prefix": "CTR", "layer": 3, "dir": "30-architecture/contracts", "requires": [["service"]]},
    "ux-flow": {"prefix": "UXF", "layer": 3, "dir": "30-architecture/ux",
                "requires": [["requirement", "capability", "persona"]]},
    "xchange": {"prefix": "XCH", "layer": 4, "dir": "40-delivery/changes",
                "requires": [["capability", "requirement", "goal", "change", "release-plan"]]},
    "test-plan": {"prefix": "TPL", "layer": 4, "dir": "40-delivery/tests",
                  "requires": [["requirement", "work", "nfr", "capability", "xchange"]]},
    "readiness": {"prefix": "RDY", "layer": 4, "dir": "40-delivery/readiness",
                  "requires": [["work", "xchange", "initiative", "capability", "requirement"]]},
    "integration": {"prefix": "IVAL", "layer": 5, "dir": "40-delivery/integration",
                    "requires": [["xchange", "contract", "work", "capability"]]},
    "release": {"prefix": "RLS", "layer": 5, "dir": "50-operations/releases",
                "requires": [["work", "release-plan", "xchange", "service"]]},
    "runbook": {"prefix": "RBK", "layer": None, "dir": "50-operations/runbooks", "requires": [["service"]]},
    "incident": {"prefix": "INC", "layer": None, "dir": "50-operations/incidents", "requires": [["service"]]},
    "outcome": {"prefix": "OUT", "layer": None, "dir": "60-evolution/outcomes",
                "requires": [["goal", "release-plan", "capability"]]},
    "retro": {"prefix": "RETRO", "layer": None, "dir": "60-evolution/retros", "requires": []},
    "waiver": {"prefix": "WVR", "layer": None, "dir": "00-governance/waivers",
               "requires": [["adr", "architecture", "constitution", "nfr"]]},
}
TYPE_ALIASES = {"fr": "requirement", "req": "requirement", "q": "question", "cr": "change", "con": "constitution",
                "vis": "vision", "per": "persona", "cap": "capability", "ana": "analysis", "arc": "architecture",
                "svc": "service", "val": "validation", "wi": "work", "feature": "work",
                "component": "service", "cmp": "service", "dom": "domain", "strat": "strategy", "res": "research",
                "elc": "elicitation", "asm": "assumption", "rpl": "release-plan", "ctr": "contract", "uxf": "ux-flow",
                "ux": "ux-flow", "xch": "xchange", "cross-change": "xchange", "tpl": "test-plan", "rdy": "readiness",
                "ival": "integration", "rls": "release", "rbk": "runbook", "inc": "incident", "out": "outcome",
                "wvr": "waiver"}

DEFAULT_STATUSES = ["draft", "proposed", "approved", "superseded", "rejected", "deprecated"]
EXEC_STATUSES = ["draft", "proposed", "approved", "in-progress", "in-review", "done", "blocked", "cancelled"]
STATUSES = {
    "task": EXEC_STATUSES,
    "work": EXEC_STATUSES,
    "initiative": EXEC_STATUSES,
    "change": ["draft", "proposed", "approved", "implemented", "rejected"],
    "question": ["open", "answered", "closed"],
    "risk": ["open", "mitigating", "accepted", "closed"],
    "validation": ["pending", "final"],
    "integration": ["pending", "final"],
    "assumption": ["open", "validated", "invalidated", "closed"],
    "incident": ["open", "mitigated", "resolved", "closed"],
    "release": EXEC_STATUSES + ["rolled-back"],
    "retro": ["draft", "final"],
    "research": ["draft", "final", "superseded"],
}
APPROVED_LIKE = {"approved", "superseded", "deprecated", "in-progress", "in-review", "done", "implemented"}
RETIRED = {"superseded", "deprecated", "rejected", "cancelled", "closed"}

REQUIRED_SECTIONS = {
    "constitution": ["Principles", "Approval policy", "Agent boundaries"],
    "vision": ["Problem", "Vision statement", "Target users", "Goals", "Non-goals", "Constraints",
               "Assumptions", "Success metrics"],
    "goal": ["Outcome", "Success metrics", "Rationale"],
    "persona": ["Who", "Jobs to be done", "Pain points"],
    "analysis": ["Question", "Findings", "Recommendation"],
    "capability": ["Description", "Business value", "Boundaries"],
    "requirement": ["Description", "Acceptance criteria"],
    "nfr": ["Requirement", "Measurable target", "Verification"],
    "risk": ["Description", "Impact", "Mitigation"],
    "architecture": ["Purpose"],
    "adr": ["Context", "Decision drivers", "Considered options", "Decision", "Trade-offs", "Consequences"],
    "service": ["Responsibility", "Owned data", "Interfaces", "Dependencies", "Consistency model", "Scaling",
                "Failure modes", "Observability"],
    "slo": ["SLI", "Objective", "Error budget policy"],
    "work": ["Request"],
    "initiative": ["Goal", "Scope", "Rollout plan"],
    "task": ["Goal", "Acceptance criteria", "Test plan", "Definition of done"],
    "validation": ["Checklist", "Verdict"],
    "question": ["Question", "Context"],
    "change": ["Motivation", "Proposed change", "Impact"],
    "strategy": ["Why", "Problem space", "Bets", "Success measures"],
    "research": ["Questions", "Method", "Findings", "Implications"],
    "elicitation": ["Topic", "Scenarios", "Questions and answers", "Playback", "Decisions"],
    "assumption": ["Assumption", "Depends on it", "How to validate"],
    "release-plan": ["Release goal", "In scope", "Out of scope", "Sequencing"],
    "domain": ["Purpose", "Boundaries", "Components"],
    "contract": ["Interface", "Consumers", "Versioning", "Compatibility"],
    "ux-flow": ["User goal", "Flow", "States", "Accessibility"],
    "xchange": ["Request", "Components", "Sequencing", "Contracts"],
    "test-plan": ["Scope", "Acceptance tests", "Scenario coverage", "Non-functional tests"],
    "readiness": ["Decisions", "Open items", "Assumptions", "Test plan", "Sign-off"],
    "integration": ["Flows tested", "Contracts", "Results", "Verdict"],
    "release": ["Contents", "Rollout", "Migrations", "Feature flags", "Rollback plan"],
    "runbook": ["When to use", "Steps", "Verification", "Escalation"],
    "incident": ["Summary", "Timeline", "Impact", "Resolution"],
    "outcome": ["Expected", "Measured", "Learnings", "Follow-ups"],
    "retro": ["What went well", "What did not", "Actions"],
    "waiver": ["Rule", "Exception", "Reason", "Mitigation"],
}
KIND_SECTIONS = {
    ("analysis", "capacity"): ["Inputs", "Estimates"],
    ("analysis", "domain"): ["Bounded contexts", "Ubiquitous language"],
    ("analysis", "feasibility"): ["Technical", "Economic", "Legal", "Operational", "Schedule"],
    ("analysis", "postmortem"): ["Timeline", "Impact", "Root cause", "Action items"],
    ("architecture", "overview"): ["System context", "Containers"],
    ("architecture", "data"): ["Consistency matrix"],
    ("architecture", "security"): ["Threat model"],
}

HASH_EXCLUDED_KEYS = {"status", "superseded_by", "assignee", "updated", "pr", "proposed_at", "started_at",
                      "done_at"}

# Work kinds are data: every key can be overridden or extended in .stratum/config.toml
# under [work.kinds.<kind>]. Add a kind = add a template (work-<kind>.md) + a config table.
DEFAULT_WORK_KINDS = {
    "spike": {"tier": 1, "checkpoints": 1,
              "traces": [["question", "assumption", "adr", "requirement", "capability", "nfr"]],
              "sections": ["Question to answer", "Time box", "Expected decision"], "fields": [],
              "evidence": ["The answer or decision is recorded and traced; no production code is merged"]},
    "feature": {"tier": 2, "checkpoints": 2, "traces": [["requirement", "capability", "change", "initiative"]],
                "sections": ["Goal", "Acceptance criteria", "Test plan"], "fields": [],
                "evidence": ["Every acceptance criterion has a passing automated test"]},
    "bugfix": {"tier": 1, "checkpoints": 1, "traces": [["requirement", "service", "nfr", "capability"]],
               "sections": ["Reproduction", "Root cause", "Fix approach", "Acceptance criteria"], "fields": [],
               "evidence": ["A regression test failed before the fix and passes after it"]},
    "improvement": {"tier": 1, "checkpoints": 1, "traces": [["service", "architecture", "adr", "nfr"]],
                    "sections": ["Motivation", "Behaviour preserved", "Acceptance criteria"], "fields": [],
                    "evidence": ["All pre-existing tests pass unchanged",
                                 "Characterization tests added where coverage was missing"]},
    "dependency": {"tier": 1, "checkpoints": 1, "traces": [["service", "architecture", "adr"]],
                   "sections": ["Packages", "Changelog review", "Security and license", "Rollback",
                                "Acceptance criteria"],
                   "fields": ["packages"], "adr_required_if": "major",
                   "evidence": ["Build and the full test suite pass", "Lockfile regenerated",
                                "`stratum deps check` passes", "Licences are on the allowed list"]},
    "performance": {"tier": 2, "checkpoints": 1, "traces": [["nfr", "slo"]],
                    "sections": ["Baseline", "Target", "Hypothesis", "Measurement method", "Acceptance criteria"],
                    "fields": ["baseline", "target"],
                    "evidence": ["Before/after measurements with the same method and environment",
                                 "Target met without breaking other NFR budgets"]},
    "security": {"tier": 1, "checkpoints": 1, "traces": [["service", "architecture", "nfr"]],
                 "sections": ["Vulnerability", "Severity", "Fix approach", "Acceptance criteria"],
                 "fields": ["severity"],
                 "evidence": ["Exploit/regression test fails before the fix and passes after it",
                              "Security scan clean for the affected component"]},
    "migration": {"tier": 2, "checkpoints": 2, "traces": [["service", "architecture", "adr"]],
                  "sections": ["Migration plan", "Rollback plan", "Backup", "Dry run", "Acceptance criteria"],
                  "fields": [], "evidence": ["Dry-run output attached", "Rollback rehearsed"]},
    "infra": {"tier": 1, "checkpoints": 1, "traces": [["architecture", "adr", "service"]],
              "sections": ["Change", "Environments", "Rollback plan", "Acceptance criteria"], "fields": [],
              "evidence": ["Pipeline or environment proof (plan/apply output, run link)"]},
    "hotfix": {"tier": 1, "checkpoints": 1, "traces": [["service", "requirement", "nfr"]],
               "sections": ["Incident", "Fix approach", "Acceptance criteria"], "fields": ["postmortem_due"],
               "postmortem_days": 5,
               "evidence": ["Regression test reproduces the incident and passes after the fix"]},
    "docs": {"tier": 0, "checkpoints": 1, "traces": [], "sections": [], "fields": [],
             "evidence": ["`stratum lint` passes"]},
}

DEFAULT_CONFIG = {
    "project": {"name": "Untitled project", "namespace": "", "docs_root": "docs", "status_file": "STATUS.md",
                "require_namespace": False, "commit_generated": True, "extends": []},
    "approval": {
        "required": ["constitution", "vision", "goal", "persona", "analysis", "capability", "requirement",
                     "nfr", "architecture", "adr", "service", "slo", "work", "task", "change", "strategy",
                     "elicitation", "release-plan", "domain", "contract", "ux-flow", "xchange", "test-plan",
                     "readiness", "release", "outcome", "waiver"],
        "require_approved_upstream": True,
        "tier0_tasks_need_record": False,
        "channels": ["terminal", "pr"],
        "approvers": {},
        "groups": {},
        "rules": [],
        "delegations": {},
        "separation_of_duties": False,
        "sla_days": 5,
    },
    "policy": {"locked": []},
    "federation": {"registry_path": "", "repo": ""},
    "index": {"max_rows": 400},
    "radar": {"file": ".stratum/tech-radar.toml", "unlisted": "warn"},
    "contracts": {"checkers": {}, "patterns": ["**/openapi*.json", "**/openapi*.y*ml", "**/swagger*.json",
                                               "**/swagger*.y*ml", "**/asyncapi*.y*ml", "**/asyncapi*.json",
                                               "**/*.proto", "**/*.graphql"],
                  "require_cr_for_breaking": True},
    "fitness": {"checks": [], "timeout_seconds": 600},
    "ops": {"slo_actuals": ".stratum/ops/slo-actuals.json", "freeze_features_when_budget_exhausted": True},
    "language": {"discussion": "mirror", "documents": "en", "keep_terms_in_english": True},
    "autonomy": {"vision": "propose", "analysis": "propose", "architecture": "propose", "planning": "propose",
                 "work_intake": "propose", "implementation": "act", "open_pr": "act"},
    "ci": {"mode": "warn"},
    "gates": {
        "mode": "local",
        "vision_requires": ["vision", "goal", "persona"],
        "analysis_requires": ["capability", "requirement", "nfr"],
        "analysis_requires_kinds": ["domain", "feasibility", "capacity"],
        "architecture_requires_kinds": ["overview", "data", "security"],
        "every_capability_has_service": True,
        "every_service_has_slo": True,
        "every_nfr_addressed": True,
        "every_must_requirement_has_task": True,
    },
    "nfr": {
        "required_categories": ["performance", "scalability", "availability", "reliability", "security",
                                "privacy", "observability", "maintainability", "cost", "compliance"],
        "allowed_categories": ["usability", "accessibility", "portability", "interoperability",
                               "data-retention", "disaster-recovery", "capacity", "localization"],
    },
    "work": {"kinds": DEFAULT_WORK_KINDS, "branch_pattern": "{kind}/{id}-{slug}"},
    "implementation": {
        "always_allowed_paths": ["docs/40-delivery/**", "docs/questions/**", "docs/changes/**",
                                 "docs/**/work/**", "docs/**/tasks/**", "docs/**/validations/**",
                                 "docs/**/tests/**", "docs/**/readiness/**", "docs/**/questions/**",
                                 "docs/**/changes/**", "docs/**/releases/**",
                                 ".stratum/memory/**", ".stratum/approvals.jsonl", "STATUS.md", "CHANGELOG.md"],
        "validator_must_differ_from_assignee": True,
        "tier0_requires_spec_validation": False,
    },
    "dependencies": {"require_declaration": True, "denied": []},
    "adoption": {"ignore": ["docs/**", ".stratum/**", ".github/**", ".gitlab/**", ".agents/**", ".claude/**",
                            ".codex/**", ".commandcode/**", ".puku-cli/**", ".gemini/**", ".cursor/**", ".kiro/**", ".opencode/**",
                            ".windsurf/**", ".clinerules/**", ".mcp.json", "opencode.json", ".aider.conf.yml",
                            ".githooks/**", ".vscode/**", ".idea/**", "**/node_modules/**", "**/vendor/**",
                            "**/dist/**", "**/build/**", "**/*.md", ".gitignore", "LICENSE*"]},
    "routing": {"signals": {}},
    "lint": {"placeholder_patterns": [r"\bTBD\b", r"\bTODO\b", r"\?\?\?", r"\{\{[^}]*\}\}"]},
    # Tool wiring. skills_dirs overrides a tool's skills folder; python pins the interpreter written into MCP
    # configs ("auto" = first Python 3.9+ found at sync time); agent_hooks / mcp switch those parts off.
    "adapters": {"skills_dirs": {}, "python": "auto", "mcp": True, "agent_hooks": True, "custom": {}},
    # Where documents live. by-type: docs/20-analysis/requirements/... (0.4 layout). scoped: governance/,
    # product/, platform/, domains/<domain>/components/<component>/... - see `stratum migrate layout`.
    "layout": {"mode": "by-type"},
    # Shaping and quality rounds before implementation (decision depth, test-first). "warn" | "error" | "off".
    "quality": {
        "test_first": "warn",
        "test_first_kinds": ["feature", "bugfix", "improvement", "performance", "security"],
        "readiness": "warn",
        "readiness_min_tier": 2,
        "ambiguity": "warn",
        "ambiguous_terms": ["fast", "quick", "easy", "user-friendly", "intuitive", "secure enough", "robust",
                            "scalable", "as needed", "as appropriate", "etc", "and so on", "tbd", "todo", "maybe",
                            "possibly", "should be fine", "hoyto", "mone hoy", "moto", "kichu ekta", "jodi lage",
                            "pore dekha jabe", "jototuku dorkar"],
        "decision_briefs": "warn",
        "horizons": ["now", "next", "later", "someday"],
        "runway": "warn",
    },
    # What the agent-side hooks enforce (Claude Code, Codex, Command Code, Gemini CLI, Cursor). The git hook and
    # CI enforce the same rules for every tool.
    "guard": {
        "protected": [".stratum/approvals.jsonl", ".github/workflows/stratum-approve.yml"],
        "human_owned": [".stratum/config.toml", "CODEOWNERS", ".github/CODEOWNERS", "docs/CODEOWNERS",
                        ".githooks/**", ".github/workflows/stratum.yml"],
        "scope": "warn",
        "block_no_verify": True,
    },
}

# Intent routing: lets an agent infer what a person is talking about without commands.
# Signals are matched case-insensitively (Latin: whole words/phrases; Bangla script: substring).
# Extend per project with [routing.signals] <intent> = ["...", ...] in config.toml.
ROUTES = {
    "onboard": {"skill": "stratum-onboard", "signals": [
        "onboard", "install stratum", "set up stratum", "setup stratum", "existing project", "existing codebase",
        "brownfield", "adopt", "adoption", "legacy code", "setup koro", "existing project e", "purono project",
        "পুরনো প্রজেক্ট", "সেটআপ", "চালু করো"]},
    "vision": {"skill": "stratum-vision", "signals": [
        "vision", "mission", "product idea", "idea", "why build", "problem statement", "target users", "north star",
        "goal", "goals", "what we want to build", "business goal", "ki banabo", "keno banabo", "lokkho", "uddesho",
        "amar idea", "kader jonno", "ভিশন", "কাদের জন্য", "লক্ষ্য", "উদ্দেশ্য", "আইডিয়া", "কি বানাব", "কেন বানাব"]},
    "shape": {"skill": "stratum-shape", "signals": [
        "what first", "build first", "first release", "mvp", "roadmap", "long term", "short term", "phase 1",
        "big idea", "facebook level", "google level", "eventually", "one day", "later on", "initially",
        "prothome", "age ki", "ekhon ki ki", "ekhon kori", "pore korbo", "long term e", "short term e", "dhape dhape",
        "প্রথমে", "পরে করব", "ধাপে ধাপে", "শুরুতে"]},
    "elicit": {"skill": "stratum-elicit", "signals": [
        "scenario", "scenarios", "edge case", "edge cases", "deep dive", "think through", "what if the user",
        "bujhecho", "bujhte parcho", "sob dik", "ki ki hote pare", "jodi user", "দৃশ্যপট", "কি কি হতে পারে",
        "বুঝেছ"]},
    "analysis": {"skill": "stratum-analysis", "signals": [
        "requirement", "requirements", "user story", "use case", "acceptance criteria", "feasibility", "feasible",
        "domain", "bounded context", "competitor", "market", "compliance", "regulation", "journey", "analysis",
        "analyze", "analyse", "kivabe korbo", "possible kina", "somvob", "requirement ki", "রিকোয়ারমেন্ট",
        "প্রয়োজন", "বিশ্লেষণ", "এনালাইসিস", "সম্ভব কিনা"]},
    "nfr": {"skill": "stratum-nfr", "signals": [
        "nfr", "non-functional", "non functional", "capacity", "traffic", "qps", "rps", "users per day", "dau", "mau",
        "storage size", "latency target", "scalability", "availability target", "uptime", "cost budget",
        "koto user", "koto traffic", "ট্রাফিক", "কত ইউজার"]},
    "architecture": {"skill": "stratum-architecture", "signals": [
        "architecture", "system design", "design the system", "microservice", "microservices", "monolith",
        "service boundary", "database design", "schema design", "api design", "event driven", "queue", "kafka",
        "cache", "caching", "sharding", "replication", "consistency", "cap theorem", "c4", "diagram",
        "high level design", "low level design", "design korbo", "architecture ki", "আর্কিটেকচার", "ডিজাইন",
        "ডাটাবেস", "মাইক্রোসার্ভিস"]},
    "decision": {"skill": "stratum-decision", "signals": [
        "which is better", "vs", "versus", "compare", "comparison", "choose", "select", "trade-off", "tradeoff",
        "should we use", "which database", "which framework", "technology choice", "tech stack", "adr",
        "konta valo", "konta use korbo", "kon ta", "compare koro", "কোনটা ভালো", "তুলনা", "বেছে নাও"]},
    "reliability": {"skill": "stratum-reliability", "signals": [
        "sla", "slo", "sli", "error budget", "rto", "rpo", "disaster recovery", "failover", "multi-region",
        "high availability", "reliability", "downtime", "ডাউনটাইম"]},
    "planning": {"skill": "stratum-planning", "signals": [
        "plan", "planning", "break down", "breakdown", "tasks", "sprint", "milestone", "roadmap", "estimate",
        "backlog", "task e vag", "vag koro", "plan koro", "পরিকল্পনা", "টাস্ক", "ভাগ করো"]},
    "work:feature": {"skill": "stratum-work", "kind": "feature", "signals": [
        "new feature", "feature", "add", "implement", "build", "allow users", "support for", "enable",
        "notun feature", "add koro", "jog koro", "banai dao", "baniye dao", "লাগবে", "নতুন ফিচার", "যোগ করো",
        "বানিয়ে দাও"]},
    "work:bugfix": {"skill": "stratum-work", "kind": "bugfix", "signals": [
        "bug", "error", "exception", "crash", "crashes", "500", "404", "fails", "failing", "broken", "not working",
        "doesn't work", "does not work", "wrong result", "stack trace", "issue", "error ashche", "error hocche",
        "kaj korche na", "kaj kore na", "vul", "problem hocche", "crash korche", "বাগ", "এরর", "কাজ করছে না",
        "ভুল", "সমস্যা হচ্ছে"]},
    "work:improvement": {"skill": "stratum-work", "kind": "improvement", "signals": [
        "refactor", "refactoring", "clean up", "cleanup", "improve code", "code quality", "tech debt",
        "technical debt", "simplify", "restructure", "duplicate code", "readability", "code improve",
        "clean koro", "valo koro", "রিফ্যাক্টর", "কোড উন্নত"]},
    "work:dependency": {"skill": "stratum-work", "kind": "dependency", "signals": [
        "upgrade", "update package", "update the package", "bump", "dependency", "dependencies", "library update",
        "package version", "version update", "npm", "pip", "composer", "maven", "gradle", "go.mod", "lockfile",
        "outdated", "upgrade koro", "version update koro", "package update", "আপগ্রেড", "ভার্সন", "প্যাকেজ"]},
    "work:performance": {"skill": "stratum-work", "kind": "performance", "signals": [
        "slow", "slower", "faster", "speed up", "optimize", "optimise", "optimization", "optimisation",
        "performance", "latency", "memory usage", "high cpu", "load time", "timeout", "bottleneck",
        "fast koro", "slow hocche", "dhir", "ধীর", "দ্রুত", "অপ্টিমাইজ", "স্লো"]},
    "work:security": {"skill": "stratum-work", "kind": "security", "signals": [
        "vulnerability", "security", "xss", "sql injection", "csrf", "ssrf", "leak", "exposed", "auth bypass", "cve",
        "pentest", "secret in code", "security issue", "নিরাপত্তা", "সিকিউরিটি"]},
    "work:migration": {"skill": "stratum-work", "kind": "migration", "signals": [
        "migrate", "migration", "schema change", "move data", "backfill", "data migration", "alter table",
        "migrate koro", "data shift", "মাইগ্রেশন"]},
    "work:infra": {"skill": "stratum-work", "kind": "infra", "signals": [
        "deploy", "deployment", "pipeline", "ci", "cd", "github actions", "docker", "kubernetes", "k8s", "helm",
        "terraform", "infrastructure", "environment", "env var", "config change", "server setup", "deploy koro",
        "ডিপ্লয়", "সার্ভার"]},
    "work:hotfix": {"skill": "stratum-work", "kind": "hotfix", "signals": [
        "production down", "prod down", "outage", "urgent", "incident", "customers affected", "hotfix", "sev1",
        "sev 1", "p0", "site down", "production e problem", "live e problem", "joruri", "জরুরি", "প্রোডাকশনে",
        "সাইট ডাউন"]},
    "work:docs": {"skill": "stratum-work", "kind": "docs", "signals": [
        "documentation", "readme", "docs", "doc update", "typo", "ডকুমেন্টেশন"]},
    "change": {"skill": "stratum-change", "signals": [
        "change the requirement", "change requirement", "change the decision", "we decided differently",
        "update the vision", "requirement changed", "scope change", "change korte chai", "bodlate chai", "bodlao",
        "পরিবর্তন", "বদলাতে চাই"]},
    "status": {"skill": "(run `stratum status` / `stratum next` and summarise)", "signals": [
        "status", "progress", "where are we", "what's next", "whats next", "next step", "report", "summary",
        "ki obostha", "kotodur", "ki baki", "next ki", "অবস্থা", "অগ্রগতি", "কি বাকি", "কতদূর"]},
    "memory": {"skill": "stratum-memory", "signals": [
        "remember", "note that", "from now on", "always", "never do", "i prefer", "my preference",
        "mone rakho", "sob somoy", "erpor theke", "মনে রাখো", "সবসময়", "এরপর থেকে"]},
    "approval": {"skill": "(chat is not an approval: give the exact approve command / PR comment)", "signals": [
        "approve", "approved", "go ahead", "looks good", "lgtm", "ship it", "accept", "thik ache", "ok koro",
        "approve koro", "এগিয়ে যাও", "ঠিক আছে", "অনুমোদন"]},
}

_STOP = set("the and for with that this from have what when where which will would should could into your our "
            "about there their them then than just also only please need want make like kore koro korte korbo "
            "ami amar tumi apni ache hobe hocche ekta eta oita kono kivabe jonno theke".split())

BEGIN, END = "<!-- stratum:begin -->", "<!-- stratum:end -->"


# =====================================================================================
# Utilities
# =====================================================================================

class StratumError(Exception):
    pass


def eprint(*a):
    print(*a, file=sys.stderr)


def now_iso():
    return _dt.datetime.now(_dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def today():
    return _dt.date.today().isoformat()


def find_root(start=None):
    p = Path(start or os.getcwd()).resolve()
    for cand in [p, *p.parents]:
        if (cand / ".stratum").is_dir():
            return cand
    raise StratumError("no .stratum/ directory here or in any parent - install Stratum first (install.py).")


def git(root, *args):
    try:
        r = subprocess.run(["git", *args], cwd=str(root), capture_output=True, text=True, encoding="utf-8",
                           errors="replace")
    except FileNotFoundError:
        return None
    return r.stdout if r.returncode == 0 else None


def is_git(root):
    return git(root, "rev-parse", "--is-inside-work-tree") is not None


def git_user(root):
    name = (git(root, "config", "user.name") or "").strip()
    return name or os.environ.get("USER") or os.environ.get("USERNAME") or "unknown"


def default_base(root):
    for ref in ("origin/main", "origin/master", "main", "master"):
        if git(root, "rev-parse", "--verify", "--quiet", ref) is not None:
            return ref
    return None


def current_branch(root):
    return (git(root, "rev-parse", "--abbrev-ref", "HEAD") or "").strip()


def slugify(title, maxlen=48):
    s = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    return s[:maxlen].rstrip("-")


def as_list(v):
    if v is None or v == "" or v == []:
        return []
    if isinstance(v, list):
        return [str(x).strip() for x in v if str(x).strip()]
    return [x.strip() for x in str(v).split(",") if x.strip()]


def fmt_list(items):
    return "[" + ", ".join(items) + "]"


def pct(a, b):
    return "n/a" if b == 0 else f"{a}/{b} ({round(100 * a / b)}%)"


def deep_merge(base, over):
    for k, v in over.items():
        if isinstance(v, dict) and isinstance(base.get(k), dict):
            deep_merge(base[k], v)
        else:
            base[k] = v
    return base


_GLOB_CACHE = {}


def glob_re(pattern):
    """Git-style glob: ** spans directories, * and ? stay inside one path segment."""
    if pattern in _GLOB_CACHE:
        return _GLOB_CACHE[pattern]
    i, out = 0, []
    while i < len(pattern):
        c = pattern[i]
        if pattern.startswith("**/", i):
            out.append("(?:.*/)?")
            i += 3
        elif pattern.startswith("**", i):
            out.append(".*")
            i += 2
        elif c == "*":
            out.append("[^/]*")
            i += 1
        elif c == "?":
            out.append("[^/]")
            i += 1
        else:
            out.append(re.escape(c))
            i += 1
    rx = re.compile("^" + "".join(out) + "$")
    _GLOB_CACHE[pattern] = rx
    return rx


def path_match(path, pattern):
    pattern = pattern.strip()
    if pattern.startswith("./"):
        pattern = pattern[2:]
    if not pattern:
        return False
    if not any(ch in pattern for ch in "*?"):
        base = pattern.rstrip("/")
        return path == base or path.startswith(base + "/")
    return bool(glob_re(pattern).match(path))


def glob_prefix(pattern):
    pattern = pattern.strip().lstrip("./")
    cut = min([pattern.find(ch) for ch in "*?[" if ch in pattern] or [len(pattern)])
    return pattern[:cut]


# =====================================================================================
# Config (tomllib on 3.11+, otherwise a small built-in TOML reader)
# =====================================================================================

def _toml_strip_comment(line):
    out, q, i = [], None, 0
    while i < len(line):
        ch = line[i]
        if q:
            out.append(ch)
            if ch == "\\" and q == '"' and i + 1 < len(line):
                out.append(line[i + 1])
                i += 2
                continue
            if ch == q:
                q = None
        elif ch in "\"'":
            q = ch
            out.append(ch)
        elif ch == "#":
            break
        else:
            out.append(ch)
        i += 1
    return "".join(out)


def _toml_balanced(s):
    depth, q, i = 0, None, 0
    while i < len(s):
        ch = s[i]
        if q:
            if ch == "\\" and q == '"':
                i += 2
                continue
            if ch == q:
                q = None
        elif ch in "\"'":
            q = ch
        elif ch in "[{":
            depth += 1
        elif ch in "]}":
            depth -= 1
        i += 1
    return depth <= 0


def _toml_split_top(s, sep=","):
    parts, buf, depth, q, i = [], [], 0, None, 0
    while i < len(s):
        ch = s[i]
        if q:
            buf.append(ch)
            if ch == "\\" and q == '"' and i + 1 < len(s):
                buf.append(s[i + 1])
                i += 2
                continue
            if ch == q:
                q = None
        elif ch in "\"'":
            q = ch
            buf.append(ch)
        elif ch in "[{":
            depth += 1
            buf.append(ch)
        elif ch in "]}":
            depth -= 1
            buf.append(ch)
        elif ch == sep and depth == 0:
            parts.append("".join(buf))
            buf = []
        else:
            buf.append(ch)
        i += 1
    if "".join(buf).strip():
        parts.append("".join(buf))
    return parts


def _toml_key(k):
    parts = []
    for part in _toml_split_top(k.strip(), "."):
        part = part.strip()
        if len(part) >= 2 and part[0] == part[-1] and part[0] in "\"'":
            part = part[1:-1]
        parts.append(part)
    return parts


def _toml_value(v):
    v = v.strip()
    if v.startswith('"""') or v.startswith("'''"):
        raise StratumError("config.toml: multi-line strings need Python 3.11+ (tomllib)")
    if v.startswith('"'):
        return json.loads(v)
    if v.startswith("'"):
        return v[1:-1]
    if v.startswith("["):
        return [_toml_value(x) for x in _toml_split_top(v[1:-1]) if x.strip()]
    if v.startswith("{"):
        out = {}
        for item in _toml_split_top(v[1:-1]):
            if item.strip():
                k, val = item.split("=", 1)
                keys = _toml_key(k)
                tgt = out
                for kk in keys[:-1]:
                    tgt = tgt.setdefault(kk, {})
                tgt[keys[-1]] = _toml_value(val)
        return out
    if v in ("true", "false"):
        return v == "true"
    num = v.replace("_", "")
    if re.fullmatch(r"[+-]?\d+", num):
        return int(num)
    if re.fullmatch(r"[+-]?\d+\.\d*([eE][+-]?\d+)?", num):
        return float(num)
    raise StratumError(f"config.toml: unsupported value: {v}")


def mini_toml(text):
    root, cur, lines, i = {}, None, text.splitlines(), 0
    cur = root
    while i < len(lines):
        line = _toml_strip_comment(lines[i]).strip()
        i += 1
        if not line:
            continue
        if line.startswith("[["):
            raise StratumError("config.toml: arrays of tables need Python 3.11+ (tomllib)")
        if line.startswith("["):
            cur = root
            for part in _toml_key(line[1:line.rindex("]")]):
                cur = cur.setdefault(part, {})
            continue
        if "=" not in line:
            raise StratumError(f"config.toml: cannot parse line: {line}")
        key, val = line.split("=", 1)
        val = val.strip()
        while (val.startswith("[") or val.startswith("{")) and not _toml_balanced(val):
            if i >= len(lines):
                raise StratumError("config.toml: unterminated array")
            val += " " + _toml_strip_comment(lines[i]).strip()
            i += 1
        keys = _toml_key(key)
        tgt = cur
        for k in keys[:-1]:
            tgt = tgt.setdefault(k, {})
        tgt[keys[-1]] = _toml_value(val)
    return root


def parse_toml(text):
    try:
        import tomllib  # type: ignore
        return tomllib.loads(text)
    except ImportError:
        pass
    try:
        import tomli  # type: ignore
        return tomli.loads(text)
    except ImportError:
        return mini_toml(text)


def _get_path(d, dotted):
    cur = d
    for part in dotted.split("."):
        if not isinstance(cur, dict) or part not in cur:
            return None
        cur = cur[part]
    return cur


def resolve_ref(root, ref, cfg=None):
    """'registry:path' -> <federation.registry_path>/path ; otherwise relative to the repository root."""
    ref = str(ref)
    if ref.startswith("registry:"):
        reg = (cfg or {}).get("federation", {}).get("registry_path", "") if cfg else ""
        if not reg:
            raise StratumError(f"'{ref}' needs [federation] registry_path in config")
        return (Path(root) / reg / ref[len("registry:"):]).resolve()
    p = Path(ref)
    return p if p.is_absolute() else (Path(root) / p).resolve()


def _load_config_file(root, path, seen):
    path = Path(path).resolve()
    if path in seen:
        raise StratumError(f"config 'extends' cycle at {path}")
    seen.add(path)
    data = parse_toml(path.read_text(encoding="utf-8"))
    ext = as_list(data.get("extends")) + as_list((data.get("project") or {}).get("extends"))
    merged = {}
    for ref in ext:
        probe = deep_merge(copy.deepcopy(DEFAULT_CONFIG), copy.deepcopy(data))
        base_path = resolve_ref(root, ref, probe)
        if not base_path.exists():
            raise StratumError(f"config extends '{ref}' but {base_path} does not exist")
        b_inherited, b_own = _load_config_file(root, base_path, seen)
        deep_merge(merged, b_inherited)
        deep_merge(merged, copy.deepcopy(b_own))
    return merged, data


def load_config(root, path=None, with_policy=False):
    cfg = copy.deepcopy(DEFAULT_CONFIG)
    path = Path(path) if path else Path(root) / ".stratum" / "config.toml"
    violations = []
    if path.exists():
        inherited, local = _load_config_file(root, path, set())
        deep_merge(cfg, inherited)
        locked = {k: copy.deepcopy(_get_path(cfg, k)) for k in as_list(_get_path(cfg, "policy.locked"))}
        deep_merge(cfg, local)
        for k, v in locked.items():
            if _get_path(cfg, k) != v:
                violations.append((k, v, _get_path(cfg, k)))
        if locked:
            cfg.setdefault("policy", {})["locked"] = list(locked)
    cfg["_policy_violations"] = violations
    return cfg


# =====================================================================================
# Frontmatter (a small, flat YAML subset so any tool/language can parse it)
#   key: scalar | key: [a, b] | key:\n  - a\n  - b
# =====================================================================================

_KEY_RE = re.compile(r"^([A-Za-z_][A-Za-z0-9_\-]*)\s*:(.*)$")


def split_frontmatter(text):
    text = text.replace("\r\n", "\n")
    if not text.startswith("---\n"):
        return None, text
    m = re.search(r"^---[ \t]*$", text[4:], re.M)
    if not m:
        return None, text
    fm = text[4:4 + m.start()]
    body = text[4 + m.end():]
    if body.startswith("\n"):
        body = body[1:]
    return fm, body


def _strip_inline_comment(v):
    out, q = [], None
    for i, ch in enumerate(v):
        if q:
            if ch == q:
                q = None
        elif ch in "\"'":
            q = ch
        elif ch == "#" and (i == 0 or v[i - 1] in " \t"):
            break
        out.append(ch)
    return "".join(out).strip()


def _split_inline_list(s):
    items, buf, q = [], [], None
    for ch in s:
        if q:
            buf.append(ch)
            if ch == q:
                q = None
        elif ch in "\"'":
            q = ch
            buf.append(ch)
        elif ch == ",":
            items.append("".join(buf))
            buf = []
        else:
            buf.append(ch)
    if "".join(buf).strip():
        items.append("".join(buf))
    return items


def parse_scalar(v):
    v = v.strip()
    if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
        return v[1:-1]
    if v.startswith("[") and v.endswith("]"):
        return [parse_scalar(x) for x in _split_inline_list(v[1:-1]) if x.strip()]
    low = v.lower()
    if low == "true":
        return True
    if low == "false":
        return False
    if low in ("null", "~"):
        return None
    if re.fullmatch(r"-?\d+", v):
        return int(v)
    if re.fullmatch(r"-?\d+\.\d+", v):
        return float(v)
    return v


def parse_frontmatter(fm_text):
    data, cur = {}, None
    for raw in fm_text.split("\n"):
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        m = _KEY_RE.match(raw)
        if m and not raw[:1].isspace():
            key, val = m.group(1), _strip_inline_comment(m.group(2))
            if val == "":
                data[key] = []
                cur = key
            else:
                data[key] = parse_scalar(val)
                cur = None
        elif cur is not None and raw.lstrip().startswith("- "):
            data[cur].append(parse_scalar(_strip_inline_comment(raw.lstrip()[2:])))
    return data


def _format_value(v):
    if isinstance(v, list):
        return fmt_list([str(x) for x in v])
    if isinstance(v, bool):
        return "true" if v else "false"
    return str(v)


def set_fm_field(text, key, value):
    text = text.replace("\r\n", "\n")
    fm, body = split_frontmatter(text)
    if fm is None:
        raise StratumError("document has no frontmatter")
    lines = fm.split("\n")
    out, i, done = [], 0, False
    while i < len(lines):
        line = lines[i]
        m = _KEY_RE.match(line)
        if m and not line[:1].isspace() and m.group(1) == key:
            out.append(f"{key}: {_format_value(value)}")
            done = True
            i += 1
            while i < len(lines) and (lines[i][:1].isspace() or lines[i].lstrip().startswith("- ")) \
                    and not _KEY_RE.match(lines[i]):
                i += 1
            continue
        out.append(line)
        i += 1
    while out and out[-1] == "":
        out.pop()
    if not done:
        out.append(f"{key}: {_format_value(value)}")
    return "---\n" + "\n".join(out) + "\n---\n" + body


def content_hash(text):
    """Hash of a document's meaning: body + frontmatter minus lifecycle keys."""
    text = text.replace("\r\n", "\n")
    fm, body = split_frontmatter(text)
    kept, skipping = [], False
    for line in (fm or "").split("\n"):
        m = _KEY_RE.match(line)
        if m and not line[:1].isspace():
            skipping = m.group(1) in HASH_EXCLUDED_KEYS
        elif not (line[:1].isspace() or line.lstrip().startswith("- ")):
            skipping = False
        if not skipping and line.strip():
            kept.append(line.rstrip())
    body_norm = "\n".join(ln.rstrip() for ln in body.split("\n")).strip()
    payload = "\n".join(kept) + "\n---\n" + body_norm
    return "sha256:" + hashlib.sha256(payload.encode("utf-8")).hexdigest()[:20]


# =====================================================================================
# Markdown sections
# =====================================================================================

def _norm_heading(h):
    h = re.sub(r"^[\d.\s]+", "", h.strip().lower())
    return re.sub(r"\s+", " ", h)


def parse_sections(body, raw=False):
    secs, cur, buf, fence = {}, None, [], False
    for line in body.split("\n"):
        if line.lstrip().startswith("```"):
            fence = not fence
        if not fence:
            m = re.match(r"^(#{1,2})\s+(.+?)\s*#*\s*$", line)
            if m:
                if cur is not None:
                    secs[cur] = "\n".join(buf)
                if len(m.group(1)) == 2:
                    cur = m.group(2).strip() if raw else _norm_heading(m.group(2))
                else:
                    cur = None
                buf = []
                continue
        if cur is not None:
            buf.append(line)
    if cur is not None:
        secs[cur] = "\n".join(buf)
    return secs


def section_content(secs, name):
    want = _norm_heading(name)
    for h, content in secs.items():
        if h == want or h.startswith(want):
            return content
    return None


def section_status(secs, name):
    content = section_content(secs, name)
    if content is None:
        return "missing"
    c = re.sub(r"<!--.*?-->", "", content, flags=re.S)
    useful = [ln for ln in c.split("\n")
              if ln.strip()
              and not re.match(r"^\s*#{3,}\s", ln)
              and not re.fullmatch(r"\s*[-*]\s*", ln)
              and not re.fullmatch(r"\s*\|?[\s|:\-]*\|?\s*", ln)]
    return "ok" if useful else "empty"


def strip_comments(text):
    # Code blocks are kept on purpose: a placeholder inside a diagram is still a placeholder.
    return re.sub(r"<!--.*?-->", "", text, flags=re.S)


# =====================================================================================
# Documents & project model
# =====================================================================================

class Doc:
    def __init__(self, path: Path, root: Path):
        self.path = path
        self.rel = path.relative_to(root).as_posix()
        self.text = path.read_text(encoding="utf-8")
        fm_text, self.body = split_frontmatter(self.text)
        self.fm = parse_frontmatter(fm_text) if fm_text is not None else None
        self._hash = None

    def set_text(self, text):
        self.text = text
        fm_text, self.body = split_frontmatter(text)
        self.fm = parse_frontmatter(fm_text) if fm_text is not None else None
        self._hash = None

    def get(self, k, default=None):
        return (self.fm or {}).get(k, default)

    @property
    def id(self):
        return str(self.get("id") or "").strip()

    @property
    def type(self):
        t = str(self.get("type") or "").strip().lower()
        return TYPE_ALIASES.get(t, t)

    @property
    def status(self):
        return str(self.get("status") or "").strip().lower()

    @property
    def title(self):
        return str(self.get("title") or "").strip()

    @property
    def kind(self):
        return str(self.get("kind") or "").strip().lower()

    @property
    def traces(self):
        return as_list(self.get("traces"))

    @property
    def priority(self):
        return str(self.get("priority") or "").strip().lower()

    @property
    def tier(self):
        try:
            return int(self.get("tier", 2))
        except (TypeError, ValueError):
            return 2

    @property
    def layer(self):
        return TYPES.get(self.type, {}).get("layer")

    @property
    def horizon(self):
        return str(self.get("horizon") or "").strip().lower()

    @property
    def retroactive(self):
        return str(self.get("origin") or "").strip().lower() == "retroactive"

    @property
    def domain(self):
        return str(self.get("domain") or "").strip().lower()

    @property
    def level(self):
        return str(self.get("level") or "").strip().lower()

    def hash(self):
        if self._hash is None:
            self._hash = content_hash(self.text)
        return self._hash

    def label(self):
        return f"{self.id} - {self.title}" if self.title else self.id


class Project:
    def __init__(self, root=None):
        self.root = Path(root).resolve() if root else find_root()
        if not (self.root / ".stratum").is_dir():
            raise StratumError(f"{self.root} has no .stratum/ directory")
        self.sdir = self.root / ".stratum"
        self.cfg = load_config(self.root)
        self.docs_root = self.root / self.cfg["project"]["docs_root"]
        self.reload()

    def namespace(self):
        return str(self.cfg["project"].get("namespace") or "")

    def reload(self):
        self.docs, self.by_id, self.duplicates = [], {}, []
        if self.docs_root.exists():
            for path in sorted(self.docs_root.rglob("*.md")):
                if any(part.startswith(".") for part in path.relative_to(self.root).parts):
                    continue
                d = Doc(path, self.root)
                if d.fm is None or not (d.get("id") or d.get("type")):
                    continue
                self.docs.append(d)
                if d.id in self.by_id:
                    self.duplicates.append(d)
                else:
                    self.by_id[d.id] = d
        self.down = defaultdict(list)
        for d in self.docs:
            for t in d.traces:
                if d.id not in self.down[t]:
                    self.down[t].append(d.id)
        self._blocks = defaultdict(list)
        self._vals = defaultdict(list)
        for d in self.docs:
            if d.type == "question" and d.status == "open":
                for b in as_list(d.get("blocks")):
                    self._blocks[b].append(d)
            elif d.type == "validation":
                self._vals[(str(d.get("target")), str(d.get("kind")).lower())].append(d)
        self._svc_index = None
        self._load_approvals()
        self._load_external()
        self._load_ops()

    def _load_external(self):
        self.external, self.external_services, self.registry = {}, [], None
        reg = self.cfg.get("federation", {}).get("registry_path", "")
        if reg:
            path = (self.root / reg / "registry.json").resolve()
        elif (self.root / "registry.json").exists() and (self.root / "catalog").is_dir():
            path = self.root / "registry.json"   # this repository is the registry
        else:
            return
        if not path.exists():
            return
        try:
            self.registry = json.loads(path.read_text(encoding="utf-8"))
        except ValueError:
            raise StratumError(f"{path} is not valid JSON - run `stratum registry build` in the registry")
        for rec in self.registry.get("documents", []):
            if rec.get("id") and rec["id"] not in self.by_id:
                self.external[rec["id"]] = rec
        self.external_services = [s for s in self.registry.get("services", [])
                                  if s.get("namespace") != self.namespace() or not self.namespace()]

    def _load_ops(self):
        self.slo_actuals = {}
        path = self.root / self.cfg["ops"]["slo_actuals"]
        if path.exists():
            try:
                self.slo_actuals = {r["slo"]: r for r in json.loads(path.read_text(encoding="utf-8")) if r.get("slo")}
            except (ValueError, TypeError, KeyError):
                self.slo_actuals = {}

    # ---- resolution across repositories -------------------------------------------
    def known(self, did):
        return did in self.by_id or did in self.external

    def type_of(self, did):
        if did in self.by_id:
            return self.by_id[did].type
        return str(self.external.get(did, {}).get("type", ""))

    def status_of(self, did):
        if did in self.by_id:
            return self.by_id[did].status
        return str(self.external.get(did, {}).get("status", ""))

    def approved_id(self, did):
        if did in self.by_id:
            return self.is_approved(self.by_id[did])
        return bool(self.external.get(did, {}).get("approved"))

    def title_of(self, did):
        if did in self.by_id:
            return self.by_id[did].title
        rec = self.external.get(did, {})
        return f"{rec.get('title', '')} [{rec.get('namespace') or rec.get('repo') or 'registry'}]"

    def frozen_services(self):
        """Services whose SLO error budget is exhausted (from imported actuals)."""
        out = {}
        for slo_id, rec in self.slo_actuals.items():
            try:
                exhausted = float(rec.get("budget_remaining", 1)) <= 0
            except (TypeError, ValueError):
                exhausted = False
            slo = self.by_id.get(slo_id)
            if exhausted and slo:
                for t in slo.traces:
                    if self.type_of(t) == "service":
                        out.setdefault(t, []).append(slo_id)
        return out

    def _load_approvals(self):
        self.approval_log, self.approvals, self.approval_records = [], {}, defaultdict(list)
        p = self.sdir / "approvals.jsonl"
        if not p.exists():
            return
        for n, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
            if not line.strip():
                continue
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                self.approval_log.append({"_bad_line": n})
                continue
            self.approval_log.append(r)
            if r.get("action", "approve") == "approve":
                self.approvals[r.get("id")] = r
                self.approval_records[r.get("id")].append(r)

    # ---- queries -------------------------------------------------------------------
    def of_type(self, *types):
        return [d for d in self.docs if d.type in types]

    def live(self, *types):
        return [d for d in self.of_type(*types) if d.status not in RETIRED]

    def kind_spec(self, d):
        if d.type != "work":
            return None
        return self.cfg["work"]["kinds"].get(d.kind)

    def children(self, d):
        return [c for c in self.downstream(d.id, ("task",)) if c.status not in RETIRED]

    def is_executable(self, d):
        return d.type == "task" or (d.type == "work" and not self.children(d))

    def approval_required(self, d):
        if d.type not in self.cfg["approval"]["required"]:
            return False
        if d.type in ("task", "work") and d.tier == 0 and not self.cfg["approval"].get("tier0_tasks_need_record", False):
            return False
        return True

    def approvers_for_current(self, d):
        """Distinct approvers whose records match the current content (and the rule's groups)."""
        recs = [r for r in self.approval_records.get(d.id, []) if r.get("hash") == d.hash()]
        rule = approval_rule(self, d)
        allowed = group_members(self, rule.get("groups", [])) if rule and rule.get("groups") else None
        names = []
        for r in recs:
            who = str(r.get("by", "")).lower().lstrip("@")
            if (allowed is None or who in allowed) and who not in names:
                names.append(who)
        return names, (int(rule.get("quorum", 1)) if rule else 1), rule

    def approval_state(self, d):
        """'ok' | 'missing' | 'stale' | 'quorum' | 'n/a'."""
        if d.status not in APPROVED_LIKE or not self.approval_required(d):
            return "n/a"
        if not self.approval_records.get(d.id):
            return "missing"
        names, need, _ = self.approvers_for_current(d)
        if not names and not [r for r in self.approval_records[d.id] if r.get("hash") == d.hash()]:
            return "stale"
        return "ok" if len(names) >= need else "quorum"

    def is_approved(self, d):
        return d.status in APPROVED_LIKE and self.approval_state(d) in ("ok", "n/a")

    def is_current_approved(self, d):
        return self.is_approved(d) and d.status not in ("superseded", "deprecated")

    def open_questions_blocking(self, doc_id):
        return list(self._blocks.get(doc_id, []))

    def validations(self, target, kind):
        return sorted(self._vals.get((target.id, kind), []), key=lambda v: v.id)

    def passing_validation(self, target, kind):
        h = target.hash()
        for v in self.validations(target, kind):
            if str(v.get("verdict")).lower() == "pass" and str(v.get("target_hash")) == h:
                return v
        return None

    def needs_spec_validation(self, d):
        return not (d.tier == 0 and not self.cfg["implementation"].get("tier0_requires_spec_validation", False))

    def downstream(self, did, types=None, approved_only=False):
        out = []
        for x in self.down.get(did, []):
            d = self.by_id.get(x)
            if not d or (types and d.type not in types):
                continue
            if approved_only and not self.is_current_approved(d):
                continue
            out.append(d)
        return out

    def closure(self, did, direction="down"):
        seen, stack, order = {did}, [did], []
        while stack:
            cur = stack.pop()
            nxt = self.down.get(cur, []) if direction == "down" else (self.by_id[cur].traces if cur in self.by_id else [])
            for n in nxt:
                if n not in seen:
                    seen.add(n)
                    stack.append(n)
                    order.append(n)
        return order

    def parent_work(self, d):
        return [self.by_id[t] for t in d.traces if t in self.by_id and self.by_id[t].type == "work"]

    def evidence_for(self, d):
        if d.type == "work":
            return list((self.kind_spec(d) or {}).get("evidence", []))
        for w in self.parent_work(d):
            ev = (self.kind_spec(w) or {}).get("evidence", [])
            if ev:
                return list(ev)
        return list(DEFAULT_WORK_KINDS["feature"]["evidence"])

    def services_for_path(self, path):
        if self._svc_index is None:
            idx = defaultdict(list)
            for s in self.live("service"):
                for g in as_list(s.get("code_paths")):
                    g = g.strip().lstrip("./")
                    head = g.split("/", 1)[0]
                    idx["*" if any(ch in head for ch in "*?[") else head].append((g, s))
            self._svc_index = idx
        head = path.split("/", 1)[0]
        out = []
        for g, s in self._svc_index.get(head, []) + self._svc_index.get("*", []):
            if s not in out and path_match(path, g):
                out.append(s)
        return out

    def next_id(self, type_, ns=None):
        ns = self.cfg["project"].get("namespace", "") if ns is None else ns
        prefix = TYPES[type_]["prefix"]
        full = f"{ns}-{prefix}" if ns else prefix
        rx = re.compile(rf"^{re.escape(full)}-(\d+)")
        nums = [0]
        for d in self.docs:
            m = rx.match(d.id)
            if m:
                nums.append(int(m.group(1)))
        tdir = self.docs_root / TYPES[type_]["dir"]
        if tdir.exists():
            for f in tdir.glob("*.md"):
                m = rx.match(f.name)
                if m:
                    nums.append(int(m.group(1)))
        return f"{full}-{max(nums) + 1:04d}"

    def enabled_tools(self):
        p = self.sdir / "adapters" / "enabled.json"
        if p.exists():
            try:
                return json.loads(p.read_text(encoding="utf-8")).get("tools", [])
            except json.JSONDecodeError:
                return []
        return []

    def repo_files(self):
        out = git(self.root, "ls-files", "--cached", "--others", "--exclude-standard") if is_git(self.root) else None
        if out is not None:
            files = [f for f in out.splitlines() if f.strip()]
        else:
            files = []
            for dirpath, dirnames, filenames in os.walk(self.root):
                dirnames[:] = [d for d in dirnames if not d.startswith(".") and d not in ("node_modules", "vendor")]
                for fn in filenames:
                    files.append(Path(dirpath, fn).relative_to(self.root).as_posix())
        ign = self.cfg["adoption"]["ignore"]
        return [f for f in files if not any(path_match(f, g) for g in ign)]


# =====================================================================================
# Rules shared by lint, check and approve
# =====================================================================================

class Issue:
    def __init__(self, level, code, where, msg):
        self.level, self.code, self.where, self.msg = level, code, where, msg

    def __str__(self):
        return f"{self.level.upper():5} {self.code:26} {self.where}: {self.msg}"

    def as_dict(self):
        return {"level": self.level, "code": self.code, "where": self.where, "message": self.msg}


ID_RE = re.compile(r"^(?:([A-Z][A-Z0-9]*)-)?([A-Z]+)-(\d{4,})$")


def _match_rule(d, match):
    for k, v in (match or {}).items():
        if k == "tier_min":
            if d.tier < int(v):
                return False
            continue
        if k == "exception":
            if bool(as_list(d.get("exception_to"))) != bool(v):
                return False
            continue
        actual = {"type": d.type, "kind": d.kind, "level": d.level, "domain": d.domain}.get(k)
        if actual is None:
            actual = str(d.get(k) or "").lower()
        wanted = [str(x).lower() for x in (v if isinstance(v, list) else [v])]
        if actual not in wanted:
            return False
    return True


def approval_rule(p, d):
    """First matching [approval] rules entry: {match = {...}, groups = [...], quorum = N, min_proposed_days = N}."""
    for r in p.cfg["approval"].get("rules", []) or []:
        if isinstance(r, dict) and _match_rule(d, r.get("match", {})):
            return r
    return None


def group_members(p, groups):
    cfg = p.cfg["approval"]
    members = set()
    for g in groups:
        members |= {x.lower().lstrip("@") for x in as_list((cfg.get("groups") or {}).get(g, []))}
    for who, dl in (cfg.get("delegations") or {}).items():
        dl = dl if isinstance(dl, dict) else {"to": dl}
        if who.lower().lstrip("@") in members and (not dl.get("until") or str(dl["until"]) >= today()):
            members |= {x.lower().lstrip("@") for x in as_list(dl.get("to"))}
    return members


def authorization_problems(p, d, by, channel):
    """Can `by` approve `d`? Checks rule groups, legacy per-type approvers, separation of duties, RFC period."""
    probs = []
    who = by.lower().lstrip("@")
    rule = approval_rule(p, d)
    if rule and rule.get("groups"):
        members = group_members(p, rule["groups"])
        if who not in members:
            probs.append(f"{by} is not in the approver group(s) {', '.join(rule['groups'])} for this document")
    if channel == "pr":
        approvers = {k: [x.lower().lstrip("@") for x in as_list(v)]
                     for k, v in (p.cfg["approval"].get("approvers") or {}).items()}
        allowed_by = approvers.get(d.type, approvers.get("*", []))
        if allowed_by and who not in allowed_by:
            probs.append(f"{by} is not an approver for {d.type} ({', '.join(allowed_by)})")
    if p.cfg["approval"].get("separation_of_duties"):
        authors = {str(d.get(k) or "").lower().lstrip("@") for k in ("author", "assignee")} - {"", "[]"}
        if who in authors:
            probs.append(f"separation of duties: {by} wrote or implements {d.id} and cannot approve it")
        if channel == "terminal" and is_git(p.root):
            last = (git(p.root, "log", "-1", "--format=%an", "--", d.rel) or "").strip().lower()
            if last and last == who and os.environ.get("STRATUM_SOD_IGNORE_GIT") != "1":
                probs.append(f"separation of duties: {by} made the last commit to {d.rel}")
    if rule and rule.get("min_proposed_days"):
        pa = str(d.get("proposed_at") or "")
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", pa):
            probs.append("this document needs a comment period: propose it with `stratum propose` first")
        else:
            opens = (_dt.date.fromisoformat(pa) + _dt.timedelta(days=int(rule["min_proposed_days"]))).isoformat()
            if today() < opens:
                probs.append(f"comment period (RFC) is open until {opens}")
    return probs


def trace_groups(p, d):
    if d.type == "work":
        spec = p.kind_spec(d) or {}
        groups = [] if d.tier == 0 else [list(g) for g in spec.get("traces", [])]
        cond = spec.get("adr_required_if")
        if cond and d.get(cond) is True:
            groups.append(["adr"])
        return groups
    groups = TYPES[d.type]["requires"]
    if d.type == "task" and d.tier == 0:
        groups = [[t for t in TYPES if t not in ("question", "validation")]]
    return groups


def required_sections(p, d):
    req = list(REQUIRED_SECTIONS.get(d.type, [])) + KIND_SECTIONS.get((d.type, d.kind), [])
    if d.type == "work":
        req += list((p.kind_spec(d) or {}).get("sections", []))
    if d.type == "question" and d.status in ("answered", "closed"):
        req.append("Answer")
    return req


def required_fields(p, d):
    if d.type == "work":
        return list((p.kind_spec(d) or {}).get("fields", []))
    return []


def work_services(p, d):
    """Service IDs a task/work item touches (direct traces, or through its parent work item)."""
    ids = [t for t in d.traces if p.type_of(t) == "service"]
    for w in p.parent_work(d) if d.type == "task" else []:
        ids += [t for t in w.traces if p.type_of(t) == "service"]
    return list(dict.fromkeys(ids))


def placeholder_hits(p, d):
    pats = [re.compile(x) for x in p.cfg["lint"]["placeholder_patterns"]]
    clean = strip_comments(d.body) + "\n" + "\n".join(f"{k}: {v}" for k, v in (d.fm or {}).items())
    return sorted({m.group(0) for r in pats for m in r.finditer(clean)})


def field_empty(v):
    return v is None or v == "" or v == [] or bool(re.search(r"\{\{[^}]*\}\}", str(v)))


def doc_readiness(p, d, assume=None):
    """Problems that would make `d` invalid once approved. `assume` = IDs treated as approved."""
    assume = assume or set()
    probs = []
    if d.type not in TYPES:
        return [f"unknown type '{d.type}'"]
    if d.status in RETIRED:
        probs.append(f"status is '{d.status}'")
    if d.type == "work" and not p.kind_spec(d):
        probs.append(f"unknown work kind '{d.kind}' (known: {', '.join(p.cfg['work']['kinds'])})")
    for t in d.traces + as_list(d.get("exception_to")):
        if not p.known(t):
            probs.append(f"references unknown ID {t}")
    for g in trace_groups(p, d):
        if not any(p.known(t) and p.type_of(t) in g for t in d.traces) and not d.retroactive:
            probs.append(f"must trace to at least one of: {', '.join(g)}")
    if p.cfg["approval"].get("require_approved_upstream", True):
        for t in d.traces:
            if p.known(t) and p.type_of(t) in p.cfg["approval"]["required"] and not p.approved_id(t) and t not in assume:
                probs.append(f"upstream {t} is not approved ({p.status_of(t)})")
    if d.type == "work" and d.kind == "feature" and p.cfg["ops"].get("freeze_features_when_budget_exhausted", True):
        frozen = p.frozen_services()
        for svc in work_services(p, d):
            if svc in frozen:
                probs.append(f"{svc} is frozen: SLO error budget exhausted ({', '.join(frozen[svc])}) - reliability work first")
    hits = placeholder_hits(p, d)
    if hits:
        probs.append("unresolved placeholder(s): " + ", ".join(hits[:6]))
    secs = parse_sections(d.body)
    for name in required_sections(p, d):
        s = section_status(secs, name)
        if s != "ok":
            probs.append(f"section '## {name}' is {s}")
    for f in required_fields(p, d):
        if field_empty(d.get(f)):
            probs.append(f"frontmatter field '{f}' is required for {d.kind} work")
    for q in p.open_questions_blocking(d.id):
        probs.append(f"open question {q.id} blocks it")
    if p.is_executable(d) and d.type in ("task", "work") and not as_list(d.get("scope")) and d.kind != "docs":
        probs.append(f"{d.type} has no 'scope'")
    if d.type == "nfr":
        cat = str(d.get("category") or "").lower()
        if cat not in set(p.cfg["nfr"]["required_categories"]) | set(p.cfg["nfr"]["allowed_categories"]):
            probs.append(f"NFR category '{cat}' is not allowed")
    if d.type == "change" and not as_list(d.get("affects")):
        probs.append("change request must list 'affects'")
    return probs


# =====================================================================================
# Lint
# =====================================================================================

def run_lint(p: Project, base=None):
    issues = []

    def add(level, code, where, msg):
        issues.append(Issue(level, code, where, msg))

    cfg = p.cfg
    allowed_cats = set(cfg["nfr"]["required_categories"]) | set(cfg["nfr"]["allowed_categories"])

    for d in p.duplicates:
        add("error", "DUPLICATE_ID", d.rel, f"ID {d.id} already used by {p.by_id[d.id].rel}")

    for d in p.docs:
        w = d.id or d.rel
        missing = [k for k in ("id", "type", "title", "status") if not d.get(k)]
        if missing:
            add("error", "FRONTMATTER", d.rel, "missing field(s): " + ", ".join(missing))
            continue
        if d.type not in TYPES:
            add("error", "UNKNOWN_TYPE", w, f"type '{d.type}' is not one of: {', '.join(TYPES)}")
            continue
        spec = TYPES[d.type]
        m = ID_RE.match(d.id)
        if not m or m.group(2) != spec["prefix"]:
            add("error", "BAD_ID", w, f"ID must look like {spec['prefix']}-0001 (or NS-{spec['prefix']}-0001)")
        if not d.path.name.startswith(d.id):
            add("warn", "FILENAME", w, f"file name should start with the ID ({d.path.name})")
        if cfg["project"].get("require_namespace") and m and m.group(1) != (p.namespace() or None):
            add("error", "NAMESPACE_REQUIRED", w, f"IDs in this repository must use the namespace '{p.namespace()}-'"
                                                  f" (fix with `stratum renumber`)")
        allowed = STATUSES.get(d.type, DEFAULT_STATUSES)
        if d.status not in allowed:
            add("error", "BAD_STATUS", w, f"status '{d.status}' not allowed for {d.type}: {', '.join(allowed)}")
        draft = d.status == "draft"
        appr = d.status in APPROVED_LIKE
        lvl = "error" if appr else "warn"

        if d.type == "work" and not p.kind_spec(d):
            add("error", "WORK_KIND", w, f"unknown kind '{d.kind}' (known: {', '.join(cfg['work']['kinds'])})")

        for t in d.traces:
            if not p.known(t):
                add("error", "TRACE_UNKNOWN", w, f"traces unknown ID {t}"
                    + ("" if p.registry is not None else " (cross-repo IDs resolve once [federation] registry_path is set)"))
            elif p.status_of(t) in ("superseded", "deprecated", "rejected") and d.status not in RETIRED | {"done"}:
                add("warn", "TRACES_RETIRED", w, f"traces {t} which is {p.status_of(t)} - review via a change request")
        for t in as_list(d.get("exception_to")):
            if not p.known(t):
                add("error", "EXCEPTION_UNKNOWN", w, f"exception_to unknown ID {t}")
        for g in trace_groups(p, d):
            if not any(p.known(t) and p.type_of(t) in g for t in d.traces):
                add("warn" if (draft or d.retroactive) else "error", "TRACE_RULE", w,
                    f"must trace to at least one of: {', '.join(g)}")

        st = p.approval_state(d)
        if st == "missing":
            add("error", "APPROVAL_MISSING", w,
                f"status '{d.status}' without a human approval record - only a human may approve {d.id}")
        elif st == "stale":
            add("error", "APPROVAL_STALE", w,
                "content changed after approval - revert the edit, or raise a change request and re-approve")
        elif st == "quorum":
            names, need, rule = p.approvers_for_current(d)
            add("error", "APPROVAL_QUORUM", w, f"needs {need} approvals from {', '.join(rule.get('groups', [])) if rule else 'approvers'};"
                                               f" has {len(names)} ({', '.join(names) or '-'})")

        if appr and cfg["approval"].get("require_approved_upstream", True):
            for t in d.traces:
                if p.known(t) and p.type_of(t) in cfg["approval"]["required"] and not p.approved_id(t):
                    add("error", "UPSTREAM_NOT_APPROVED", w, f"approved, but upstream {t} is not approved")
        if d.type == "work" and d.kind == "feature" and d.status in ("draft", "proposed", "approved") \
                and cfg["ops"].get("freeze_features_when_budget_exhausted", True):
            frozen = p.frozen_services()
            for svc in work_services(p, d):
                if svc in frozen:
                    add("error" if appr else "warn", "BUDGET_FREEZE", w,
                        f"{svc} has exhausted its error budget ({', '.join(frozen[svc])}): feature work is frozen")
        if d.type == "initiative":
            for c in as_list(d.get("children")):
                if not p.known(c):
                    add("warn" if p.registry is None else "error", "INITIATIVE_CHILD", w, f"child {c} not found locally or in the registry")
        if d.type == "adr":
            known_checks = {str(c.get("id")) for c in cfg["fitness"].get("checks", []) if isinstance(c, dict)}
            for fid in as_list(d.get("fitness")):
                if fid not in known_checks:
                    add("warn", "FITNESS_UNKNOWN", w, f"fitness check '{fid}' is not defined in [fitness] checks")

        if not draft and d.type not in ("question", "validation"):
            hits = placeholder_hits(p, d)
            if hits:
                add(lvl, "PLACEHOLDER", w, "unresolved placeholder(s): " + ", ".join(hits[:5]))

        if not draft:
            secs = parse_sections(d.body)
            for name in required_sections(p, d):
                s = section_status(secs, name)
                if s != "ok":
                    add(lvl, "SECTION_" + s.upper(), w, f"section '## {name}' is {s}")
            for f in required_fields(p, d):
                if field_empty(d.get(f)):
                    add(lvl, "WORK_FIELD", w, f"frontmatter field '{f}' is required for {d.kind} work")

        # ---- type specific ------------------------------------------------------------
        if d.type == "nfr":
            cat = str(d.get("category") or "").lower()
            if cat not in allowed_cats:
                add("warn" if draft else "error", "NFR_CATEGORY", w,
                    f"category '{cat}' must be one of: {', '.join(sorted(allowed_cats))}")
        if d.type == "slo":
            obj, sla = d.get("objective"), d.get("sla")
            if isinstance(obj, (int, float)) and isinstance(sla, (int, float)) and sla > obj:
                add("error", "SLA_STRICTER_THAN_SLO", w, f"external SLA ({sla}) must be looser than the internal SLO ({obj})")
            if not draft and not isinstance(obj, (int, float)):
                add("warn", "SLO_OBJECTIVE", w, "frontmatter 'objective' should be a number such as 99.95")
        if d.type == "service":
            if not draft and not as_list(d.get("code_paths")):
                add("warn", "SERVICE_CODE_PATHS", w, "declare 'code_paths' so files can be mapped to this service")
        if d.type in ("task", "work"):
            exe = p.is_executable(d)
            if exe and not draft and not as_list(d.get("scope")) and d.kind != "docs":
                add(lvl, "TASK_SCOPE", w, f"{d.type} must declare 'scope' (paths the implementer may change)")
            if exe and d.status in ("in-progress", "in-review", "done"):
                if p.needs_spec_validation(d) and not p.passing_validation(d, "spec"):
                    add("error", "SPEC_VALIDATION", w,
                        f"'{d.status}' requires a passing spec validation of the current version (stratum validation {d.id} --kind spec)")
            if exe and d.status == "done" and not p.passing_validation(d, "code"):
                add("error", "CODE_VALIDATION", w, "'done' requires a passing code validation of the current version")
            if d.type == "work" and not exe and d.status == "done":
                open_children = [c.id for c in p.children(d) if c.status != "done"]
                if open_children:
                    add("error", "WORK_CHILDREN", w, f"'done' but child tasks are not done: {', '.join(open_children)}")
            if exe and cfg["implementation"].get("validator_must_differ_from_assignee", True):
                a = str(d.get("assignee") or "").strip().lower()
                if a and a != "[]":
                    for kind in ("spec", "code"):
                        for v in p.validations(d, kind):
                            if str(v.get("validator") or "").strip().lower() == a:
                                add("error", "VALIDATOR_NOT_INDEPENDENT", v.id, f"validator '{a}' is also the assignee of {d.id}")
            if exe and as_list(d.get("scope")):
                svc = [p.by_id[t] for t in d.traces if t in p.by_id and p.by_id[t].type == "service"]
                for wi in p.parent_work(d):
                    svc += [p.by_id[t] for t in wi.traces if t in p.by_id and p.by_id[t].type == "service"]
                cps = [glob_prefix(c) for s in svc for c in as_list(s.get("code_paths"))]
                if cps:
                    for g in as_list(d.get("scope")):
                        gp = glob_prefix(g)
                        if not any(gp.startswith(c) or c.startswith(gp) for c in cps):
                            add("warn", "SCOPE_OUTSIDE_SERVICE", w, f"scope '{g}' is outside the code_paths of the services it traces")
            if d.type == "work" and d.kind == "hotfix" and d.status in ("in-review", "done"):
                due = str(d.get("postmortem_due") or "")
                pm = [a for a in p.downstream(d.id, ("analysis",)) if a.kind == "postmortem" and p.is_approved(a)]
                if not pm and re.fullmatch(r"\d{4}-\d{2}-\d{2}", due) and due < today():
                    add("error", "POSTMORTEM_OVERDUE", w, f"hotfix postmortem was due {due} - write an analysis --kind postmortem tracing {d.id}")
        if d.type == "validation":
            tgt = p.by_id.get(str(d.get("target")))
            verdict = str(d.get("verdict")).lower()
            if not tgt or tgt.type not in ("task", "work"):
                add("error", "VALIDATION_TARGET", w, "target must be an existing task or work item")
            if str(d.get("kind")).lower() not in VALIDATION_KINDS:
                add("error", "VALIDATION_KIND", w, "kind must be one of " + ", ".join(VALIDATION_KINDS))
            if verdict not in ("pending", "pass", "fail"):
                add("error", "VALIDATION_VERDICT", w, "verdict must be pending, pass or fail")
            if field_empty(d.get("validator")) and verdict in ("pass", "fail"):
                add("error", "VALIDATION_VALIDATOR", w, "a finished validation must name its 'validator'")
            if tgt and verdict in ("pass", "fail") and str(d.get("target_hash")) != tgt.hash():
                add("warn", "VALIDATION_OUTDATED", w, f"validated an older version of {tgt.id} - re-validate if still relevant")
        if d.type == "change":
            aff = as_list(d.get("affects"))
            for a_ in aff:
                if a_ not in p.by_id:
                    add("error", "CHANGE_AFFECTS", w, f"affects unknown ID {a_}")
            if not aff and not draft:
                add("error", "CHANGE_AFFECTS", w, "change request must list 'affects'")
        if d.type == "question":
            for b in as_list(d.get("blocks")):
                if b not in p.by_id:
                    add("error", "QUESTION_BLOCKS", w, f"blocks unknown ID {b}")
        for k in ("packet", "depends_on"):
            for x in as_list(d.get(k)):
                if x not in p.by_id:
                    add("error", "UNKNOWN_REFERENCE", w, f"'{k}' lists unknown ID {x}")
        if d.status == "superseded" and str(d.get("superseded_by") or "") not in p.by_id:
            add("error", "SUPERSEDED_BY", w, "a superseded document must name an existing 'superseded_by'")

    for q in p.of_type("question"):
        if q.status != "open":
            continue
        for b in as_list(q.get("blocks")):
            d = p.by_id.get(b)
            if not d:
                continue
            if d.type in ("task", "work") and d.status in ("in-progress", "in-review", "done"):
                add("error", "BLOCKED_BY_QUESTION", d.id, f"{q.id} is open and blocks this work - set status 'blocked' until answered")
            elif d.status in APPROVED_LIKE:
                add("warn", "BLOCKED_BY_QUESTION", d.id, f"{q.id} is open and blocks this approved document - review it")

    for k, inherited, local in cfg.get("_policy_violations", []):
        add("error", "POLICY_OVERRIDE", ".stratum/config.toml",
            f"'{k}' is locked by the organisation policy ({inherited!r}); this repository sets {local!r}")
    sla = int(cfg["approval"].get("sla_days", 0) or 0)
    if sla:
        for d in p.docs:
            pa = str(d.get("proposed_at") or "")
            if d.status == "proposed" and re.fullmatch(r"\d{4}-\d{2}-\d{2}", pa):
                age = (_dt.date.today() - _dt.date.fromisoformat(pa)).days
                if age > sla:
                    add("warn", "APPROVAL_OVERDUE", d.id, f"waiting {age} days for approval (SLA {sla} days)")

    channels = set(cfg["approval"].get("channels", ["terminal", "pr"]))
    approvers = {k: [a.lower().lstrip("@") for a in as_list(v)] for k, v in cfg["approval"].get("approvers", {}).items()}
    for r in p.approval_log:
        if "_bad_line" in r:
            add("error", "APPROVAL_LOG", ".stratum/approvals.jsonl", f"line {r['_bad_line']} is not valid JSON")
            continue
        if r.get("id") not in p.by_id:
            add("warn", "APPROVAL_LOG", ".stratum/approvals.jsonl", f"record for unknown ID {r.get('id')}")
        ch = r.get("channel", "terminal")
        if r.get("action", "approve") == "approve" and ch not in channels:
            add("error", "APPROVAL_CHANNEL", str(r.get("id")), f"approved through channel '{ch}', which config does not allow")
        if ch == "pr":
            allowed_by = approvers.get(str(r.get("type")), approvers.get("*", []))
            if allowed_by and str(r.get("by", "")).lower().lstrip("@") not in allowed_by:
                add("error", "APPROVER_NOT_ALLOWED", str(r.get("id")), f"{r.get('by')} is not an approver for {r.get('type')}")
    if base:
        old = git(p.root, "show", f"{base}:.stratum/approvals.jsonl")
        if old is not None:
            cur_path = p.sdir / "approvals.jsonl"
            cur = cur_path.read_text(encoding="utf-8") if cur_path.exists() else ""
            if not cur.replace("\r\n", "\n").startswith(old.replace("\r\n", "\n")):
                add("error", "APPROVAL_LOG_REWRITTEN", ".stratum/approvals.jsonl",
                    f"the approval log is append-only, but lines were changed or removed compared with {base}")

    fpath = p.sdir / "memory" / "foundation.md"
    if fpath.exists():
        text = re.sub(r"<!--.*?-->", lambda m_: "\n" * m_.group(0).count("\n"), fpath.read_text(encoding="utf-8"), flags=re.S)
        for n, line in enumerate(text.splitlines(), 1):
            if not re.match(r"^\s*[-*]\s+\S", line):
                continue
            where = f".stratum/memory/foundation.md:{n}"
            srcs = re.findall(r"\[src:\s*([^\]]+)\]", line)
            if not srcs:
                add("warn", "MEMORY_SOURCE", where, "every memory fact must cite its source: [src: ID]")
            for s in srcs:
                for sid in as_list(s):
                    if sid not in p.by_id:
                        add("error", "MEMORY_SOURCE", where, f"cites unknown ID {sid}")
                    elif not p.is_current_approved(p.by_id[sid]):
                        add("warn", "MEMORY_SOURCE", where, f"cites {sid}, which is not (or no longer) approved")

    skill_src = p.sdir / "skills"
    profiles = tool_profiles(cfg)
    for tool in p.enabled_tools():
        sd = skills_dir_for(cfg, tool, profiles.get(tool, {}))
        if not sd or not skill_src.exists():
            continue
        drift = 0
        for sk in skill_src.glob("*/SKILL.md"):
            tgt = p.root / sd / sk.parent.name / "SKILL.md"
            if not tgt.exists() or tgt.read_bytes() != sk.read_bytes():
                drift += 1
        if drift:
            add("warn", "ADAPTER_DRIFT", sd, f"{drift} skill(s) out of sync with .stratum/skills - run `stratum sync`")
    lint_v05(p, add)
    return issues


# =====================================================================================
# Gates
# =====================================================================================

def gate_check(p: Project, layer: int):
    """Return the open items that keep a layer's exit gate closed (empty list = passed)."""
    g = p.cfg["gates"]
    R = []

    def A(t):
        return [d for d in p.of_type(t) if p.is_current_approved(d)]

    if layer == 0:
        if not A("constitution"):
            R.append("constitution (CON) is not approved")
    elif layer == 1:
        for t in g["vision_requires"]:
            if not A(t):
                R.append(f"no approved {t}")
        for t in ("vision", "goal", "persona"):
            for d in p.live(t):
                if not p.is_approved(d):
                    R.append(f"{d.id} not approved ({d.status})")
    elif layer == 2:
        for t in g["analysis_requires"]:
            if not A(t):
                R.append(f"no approved {t}")
        for k in g["analysis_requires_kinds"]:
            if not [d for d in A("analysis") if d.kind == k]:
                R.append(f"no approved analysis of kind '{k}'")
        cats = {str(d.get("category")).lower() for d in A("nfr")}
        for c in p.cfg["nfr"]["required_categories"]:
            if c not in cats:
                R.append(f"no approved NFR for category '{c}'")
        for d in p.live("requirement"):
            if d.priority == "must" and not p.is_approved(d):
                R.append(f"must-have {d.id} not approved ({d.status})")
        for c in A("capability"):
            if cap_horizon(p, c) in ("next", "later", "someday"):
                continue  # specified when it moves to 'now'; runway lint covers it meanwhile
            if not p.downstream(c.id, ("requirement",)):
                R.append(f"{c.id} has no functional requirements")
    elif layer == 3:
        for k in g["architecture_requires_kinds"]:
            if not [d for d in A("architecture") if d.kind == k]:
                R.append(f"no approved architecture view of kind '{k}'")
        if not A("adr"):
            R.append("no approved ADR")
        if not A("service"):
            R.append("no approved service")
        for d in p.live("adr", "service", "slo", "architecture"):
            if d.status == "proposed":
                R.append(f"{d.id} awaiting approval")
        if g["every_capability_has_service"]:
            for c in A("capability"):
                if cap_horizon(p, c) in ("next", "later", "someday"):
                    continue
                if not p.downstream(c.id, ("service",), approved_only=True):
                    R.append(f"{c.id} is not served by an approved service")
        if g["every_service_has_slo"]:
            for s in A("service"):
                if not p.downstream(s.id, ("slo",), approved_only=True):
                    R.append(f"{s.id} has no approved SLO")
        if g["every_nfr_addressed"]:
            for n in A("nfr"):
                if not p.downstream(n.id, ("adr", "architecture", "slo", "service"), approved_only=True):
                    R.append(f"{n.id} is not addressed by an approved ADR/architecture/SLO/service")
    elif layer == 4:
        if not A("task") and not A("work"):
            R.append("no approved task or work item")
        if g["every_must_requirement_has_task"]:
            for r in A("requirement"):
                if r.priority == "must" and not [t for t in p.downstream(r.id, ("task", "work")) if p.is_approved(t)]:
                    R.append(f"must-have {r.id} has no approved task or work item")
    elif layer == 5:
        items = [d for d in p.live("task", "work")]
        if not items:
            R.append("no tasks or work items")
        for t in items:
            if t.status != "done":
                R.append(f"{t.id} is {t.status}")
    return R


# =====================================================================================
# STATUS.md
# =====================================================================================

def adoption_stats(p: Project):
    files = p.repo_files()
    services = p.live("service")
    globs = [(s, as_list(s.get("code_paths"))) for s in services]
    covered = [f for f in files if any(path_match(f, g) for _, gl in globs for g in gl)]
    retro = [d for d in p.docs if d.retroactive]
    retro_ok = [d for d in retro if p.is_approved(d)]
    return {"files": len(files), "covered": len(covered), "services": len(services),
            "services_with_paths": sum(1 for _, gl in globs if gl),
            "services_with_slo": sum(1 for s in services if p.downstream(s.id, ("slo",), approved_only=True)),
            "retro": len(retro), "retro_ok": len(retro_ok)}


def build_status(p: Project, issues):
    cfg = p.cfg
    errs = [i for i in issues if i.level == "error"]
    warns = [i for i in issues if i.level != "error"]
    L = [f"# Project status - {cfg['project']['name']}", "",
         "<!-- GENERATED by `stratum status`. Do not edit by hand: change the documents instead. -->",
         f"_Generated {now_iso()} - Stratum {VERSION} - {len(p.docs)} documents - "
         f"lint: {len(errs)} error(s), {len(warns)} warning(s) - gate mode: {cfg['gates']['mode']} - "
         f"CI mode: {cfg['ci']['mode']}_", ""]

    L += ["## Layer gates", "", "| Layer | Documents | Approved | Proposed | Draft | Gate |", "|---|---|---|---|---|---|"]
    first_open = None
    for layer in range(0, 6):
        docs = [d for d in p.docs if d.layer == layer and d.type != "validation" and d.status not in RETIRED]
        approved = sum(1 for d in docs if p.is_approved(d))
        proposed = sum(1 for d in docs if d.status == "proposed")
        draft = sum(1 for d in docs if d.status == "draft")
        reasons = gate_check(p, layer)
        if reasons and first_open is None and layer < 5:
            first_open = (layer, reasons)
        icon, gate = ("✅", "passed") if not reasons else ("⛔", f"open ({len(reasons)})")
        L.append(f"| {layer} {LAYERS[layer]} | {len(docs)} | {approved} | {proposed} | {draft} | {icon} {gate} |")
    L.append("")

    pending = [d for d in p.docs if d.status == "proposed"]
    integrity = [(d, p.approval_state(d)) for d in p.docs if p.approval_state(d) in ("missing", "stale")]
    oq = [q for q in p.of_type("question") if q.status == "open"]
    L += ["## Needs human attention", "", "### Awaiting approval", ""]
    def _await_line(d):
        extra = []
        pa = str(d.get("proposed_at") or "")
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", pa):
            age = (_dt.date.today() - _dt.date.fromisoformat(pa)).days
            sla = int(cfg["approval"].get("sla_days", 0) or 0)
            extra.append(f"waiting {age} d" + (" **overdue**" if sla and age > sla else ""))
        names, need, rule = p.approvers_for_current(d)
        if need > 1 or names:
            extra.append(f"approvals {len(names)}/{need}")
        return (f"- `{d.id}` {d.title} ({d.type}{'/' + d.kind if d.kind else ''}) - `{d.rel}`"
                + (" - " + ", ".join(extra) if extra else ""))
    L += [_await_line(d) for d in pending] or ["_None._"]
    L += ["", "### Approval integrity problems", ""]
    L += [f"- `{d.id}` {d.title}: approval **{s}**" for d, s in integrity] or ["_None._"]
    L += ["", "### Open questions", ""]
    L += [f"- `{q.id}` {q.title}" + (f" - blocks {', '.join(as_list(q.get('blocks')))}" if as_list(q.get('blocks')) else "")
          for q in oq] or ["_None._"]
    L += ["", "### Next gate items", ""]
    if first_open:
        layer, reasons = first_open
        L += [f"Layer {layer} {LAYERS[layer]} (skill: `{LAYER_SKILL[layer]}`):", ""]
        L += [f"- {r}" for r in reasons[:20]]
        if len(reasons) > 20:
            L.append(f"- ... and {len(reasons) - 20} more")
    else:
        L.append("_All planning gates passed._")
    L.append("")

    must = [r for r in p.live("requirement") if r.priority == "must"]
    must_task = [r for r in must if [t for t in p.downstream(r.id, ("task", "work")) if p.is_approved(t)]]
    caps = [c for c in p.live("capability") if p.is_approved(c)]
    caps_svc = [c for c in caps if p.downstream(c.id, ("service",), approved_only=True)]
    svcs = [s for s in p.live("service") if p.is_approved(s)]
    svcs_slo = [s for s in svcs if p.downstream(s.id, ("slo",), approved_only=True)]
    nfrs = [n for n in p.live("nfr") if p.is_approved(n)]
    nfr_addr = [n for n in nfrs if p.downstream(n.id, ("adr", "architecture", "slo", "service"), approved_only=True)]
    reqs = [r for r in p.live("requirement") if p.is_approved(r)]
    reqs_down = [r for r in reqs if p.down.get(r.id)]
    L += ["## Traceability coverage", "", "| Metric | Value |", "|---|---|",
          f"| Must-have requirements with an approved task/work item | {pct(len(must_task), len(must))} |",
          f"| Approved requirements with downstream design/work | {pct(len(reqs_down), len(reqs))} |",
          f"| Approved capabilities served by an approved service | {pct(len(caps_svc), len(caps))} |",
          f"| Approved services with an approved SLO | {pct(len(svcs_slo), len(svcs))} |",
          f"| Approved NFRs addressed by ADR/architecture/SLO/service | {pct(len(nfr_addr), len(nfrs))} |", ""]

    domains = sorted({d.domain for d in p.docs if d.domain})
    if domains:
        L += ["## Domains", "", "| Domain | Documents | Approved | Proposed | Open questions | Work in flight | Services | Services with SLO |",
              "|---|---|---|---|---|---|---|---|"]
        for dom in domains:
            ds = [d for d in p.docs if d.domain == dom]
            sv = [d for d in ds if d.type == "service" and d.status not in RETIRED]
            L.append(f"| {dom} | {len(ds)} | {sum(1 for d in ds if p.is_approved(d))} | "
                     f"{sum(1 for d in ds if d.status == 'proposed')} | "
                     f"{sum(1 for d in ds if d.type == 'question' and d.status == 'open')} | "
                     f"{sum(1 for d in ds if d.type in ('work', 'task') and d.status in ('approved', 'in-progress', 'in-review', 'blocked'))} | "
                     f"{len(sv)} | {sum(1 for s_ in sv if p.downstream(s_.id, ('slo',), approved_only=True))} |")
        L.append("")
    if p.slo_actuals:
        frozen = p.frozen_services()
        L += ["## Reliability (actuals)", "", "| SLO | Service | Objective | Actual | Budget remaining | As of |", "|---|---|---|---|---|---|"]
        for sid, r in sorted(p.slo_actuals.items()):
            slo = p.by_id.get(sid)
            svc = ", ".join(t for t in (slo.traces if slo else []) if p.type_of(t) == "service")
            obj = slo.get("objective") if slo else r.get("objective", "")
            try:
                br = f"{float(r.get('budget_remaining', 0)) * 100:.0f}%"
            except (TypeError, ValueError):
                br = str(r.get("budget_remaining"))
            L.append(f"| `{sid}` | {svc} | {obj} | {r.get('actual', '')} | {br} | {r.get('as_of', '')} |")
        L.append("")
        if frozen:
            L += ["**Feature work frozen** (error budget exhausted): " + ", ".join(f"`{k}`" for k in frozen), ""]
    fpath = p.sdir / "ops" / "fitness-results.json"
    if fpath.exists():
        try:
            fr = json.loads(fpath.read_text(encoding="utf-8"))
            res = fr.get("results", [])
            L += ["## Fitness functions", "", f"Last run {fr.get('at')} at `{fr.get('commit')}`: "
                  f"{sum(1 for r in res if r.get('ok'))}/{len(res)} passing.", ""]
            L += [f"- FAIL `{r.get('id')}` ({r.get('adr')})" for r in res if not r.get("ok")]
            L.append("")
        except ValueError:
            pass
    m = compute_metrics(p)
    L += ["## Delivery metrics", "", "| Metric | Value |", "|---|---|",
          f"| Approval lead time (median / p90 days) | {m['approval_lead_days_median']} / {m['approval_lead_days_p90']} |",
          f"| Work cycle time approved→done (median / p90 days) | {m['work_cycle_days_median']} / {m['work_cycle_days_p90']} |",
          f"| Spec validation first-pass rate | {pct(*m['spec_first_pass'])} |",
          f"| Code validation first-pass rate | {pct(*m['code_first_pass'])} |",
          f"| Rework (more than one code validation) | {pct(*m['rework_items'])} |",
          f"| Escaped defects (bugfix/hotfix with caused_by) | {pct(*m['escaped_defects'])} |", ""]

    ad = adoption_stats(p)
    L += ["## Adoption coverage", "", "| Metric | Value |", "|---|---|",
          f"| Source files mapped to a documented service (`code_paths`) | {pct(ad['covered'], ad['files'])} |",
          f"| Services with `code_paths` | {pct(ad['services_with_paths'], ad['services'])} |",
          f"| Services with an approved SLO | {pct(ad['services_with_slo'], ad['services'])} |",
          f"| Retroactive (as-is) documents approved | {pct(ad['retro_ok'], ad['retro'])} |", ""]

    work = p.of_type("work")
    L += ["## Work items by kind", "", "| Kind | Open | In progress / review | Done | Blocked |", "|---|---|---|---|---|"]
    kinds = sorted({w.kind for w in work})
    for k in kinds:
        ws = [w for w in work if w.kind == k]
        L.append(f"| {k} | {sum(1 for w in ws if w.status in ('draft', 'proposed', 'approved'))} | "
                 f"{sum(1 for w in ws if w.status in ('in-progress', 'in-review'))} | "
                 f"{sum(1 for w in ws if w.status == 'done')} | {sum(1 for w in ws if w.status == 'blocked')} |")
    if not kinds:
        L.append("| - | - | - | - | - |")
    L.append("")

    items = p.of_type("task", "work")
    by = defaultdict(list)
    for t in items:
        by[t.status].append(t)
    L += ["## Delivery (tasks + work items)", "", "| Status | Count |", "|---|---|"]
    L += [f"| {s} | {len(by.get(s, []))} |" for s in EXEC_STATUSES]
    L.append("")
    active = by.get("in-progress", []) + by.get("in-review", []) + by.get("blocked", [])
    if active:
        L += ["Active and blocked:", ""]
        L += [f"- `{t.id}` {t.title} - {t.status} - {str(t.get('assignee') or 'unassigned')}" for t in active]
        L.append("")

    recent = [r for r in p.approval_log if "_bad_line" not in r][-12:][::-1]
    L += ["## Recent human decisions", "", "| When (UTC) | Action | ID | Title | By | Channel |", "|---|---|---|---|---|---|"]
    L += [f"| {r.get('at', '')} | {r.get('action', 'approve')} | `{r.get('id')}` | {r.get('title', '')} | "
          f"{r.get('by', '')} | {r.get('channel', 'terminal')} |" for r in recent] or ["| - | - | - | - | - | - |"]
    L.append("")

    risks = [r for r in p.of_type("risk") if r.status in ("open", "mitigating")]
    L += ["## Open risks", "", "| ID | Title | Severity | Likelihood | Status |", "|---|---|---|---|---|"]
    L += [f"| `{r.id}` | {r.title} | {r.get('severity', '')} | {r.get('likelihood', '')} | {r.status} |" for r in risks] \
        or ["| - | - | - | - | - |"]
    L += ["", "## Lint findings", ""]
    if issues:
        L.append("```")
        L += [str(i) for i in issues[:30]]
        if len(issues) > 30:
            L.append(f"... {len(issues) - 30} more (run `stratum lint`)")
        L.append("```")
    else:
        L.append("_Clean._")
    L.append("")
    return "\n".join(L)


def _strip_generated_line(text):
    return "\n".join(ln for ln in text.splitlines() if not ln.startswith("_Generated "))


def _index_rows(p, docs):
    L = ["| ID | Type | Status | Title | Summary | Path |", "|---|---|---|---|---|---|"]
    for d in sorted(docs, key=lambda x: x.id):
        mark = d.status + (" ✓" if p.is_approved(d) and p.approval_required(d) else "")
        summ = str(d.get("summary") or "").replace("|", "/")
        L.append(f"| {d.id} | {d.type}{('/' + d.kind) if d.kind else ''} | {mark} | {d.title} | {summ} | {d.rel} |")
    return L


def write_index(p: Project):
    head = ["# Document index", "",
            "<!-- GENERATED by `stratum index`. Load this first, then open only the documents you need.",
            "     Large projects: this file is a summary; per-domain indexes live in .stratum/memory/index/.",
            "     Use `stratum search \"...\"` to find documents by content. -->", ""]
    out = p.sdir / "memory" / "index.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    max_rows = int(p.cfg.get("index", {}).get("max_rows", 400) or 400)
    if len(p.docs) <= max_rows:
        L = list(head)
        groups = defaultdict(list)
        for d in p.docs:
            groups[d.layer if d.layer is not None else 99].append(d)
        for layer in sorted(groups):
            name = LAYERS.get(layer, "Cross-cutting (questions, changes)")
            L += [f"## {layer if layer != 99 else '-'} {name}", ""] + _index_rows(p, groups[layer]) + [""]
        out.write_text("\n".join(L), encoding="utf-8")
        return out
    by_dom = defaultdict(list)
    for d in p.docs:
        by_dom[d.domain or "general"].append(d)
    idir = p.sdir / "memory" / "index"
    idir.mkdir(parents=True, exist_ok=True)
    L = list(head) + [f"{len(p.docs)} documents in {len(by_dom)} domain(s).", "",
                      "## Domains", "", "| Domain | Documents | Approved | Proposed | Open work | Index |", "|---|---|---|---|---|---|"]
    for dom in sorted(by_dom):
        ds = by_dom[dom]
        L.append(f"| {dom} | {len(ds)} | {sum(1 for d in ds if p.is_approved(d))} | "
                 f"{sum(1 for d in ds if d.status == 'proposed')} | "
                 f"{sum(1 for d in ds if d.type in ('work', 'task') and d.status in ('approved', 'in-progress', 'in-review', 'blocked'))} | "
                 f"`.stratum/memory/index/{dom}.md` |")
        (idir / f"{dom}.md").write_text("\n".join([f"# Index - domain {dom}", "",
                                                   "<!-- GENERATED by `stratum index`. -->", ""] + _index_rows(p, ds)) + "\n",
                                        encoding="utf-8")
    top = [d for d in p.docs if d.layer in (0, 1) or d.level == "enterprise" or d.type in ("initiative",)]
    L += ["", "## Governance, vision and enterprise-level documents", ""] + _index_rows(p, top[:max_rows])
    out.write_text("\n".join(L) + "\n", encoding="utf-8")
    return out


def regenerate(p: Project):
    p.reload()
    issues = run_lint(p)
    (p.root / p.cfg["project"]["status_file"]).write_text(build_status(p, issues), encoding="utf-8")
    write_index(p)


# =====================================================================================
# Adapters (tool independence)
# =====================================================================================

def upsert_block(path: Path, block: str):
    block = block.strip("\n")
    wrapped = f"{BEGIN}\n{block}\n{END}"
    if path.exists():
        txt = path.read_text(encoding="utf-8")
        if BEGIN in txt and END in txt:
            new = txt.split(BEGIN)[0] + wrapped + txt.split(END, 1)[1]
        else:
            new = txt.rstrip("\n") + "\n\n" + wrapped + "\n"
    else:
        new = wrapped + "\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(new, encoding="utf-8")


# =====================================================================================
# AI tool integrations (data-driven)
#
# Every entry was checked against the tool's own documentation on TOOLS_VERIFIED; `docs` links
# the page. What a tool does not document is left out instead of guessed: AGENTS.md, the git
# pre-commit hook and CI apply to every tool anyway. Projects add tools of their own with
# [adapters.custom.<name>] in config.toml (see `stratum tools custom`).
# =====================================================================================

TOOLS_VERIFIED = "2026-12-11"

TOOL_PROFILES = {
    "agents": {
        "name": "AGENTS.md standard (any agent)",
        "skills": ".agents/skills",
        "docs": "https://agents.md",
        "summary": "AGENTS.md + .agents/skills. Read natively by Codex, Cursor, Copilot, Gemini CLI, OpenCode, Command Code, "
                   "Windsurf, Amp, Antigravity, Zed, Warp, Junie, Roo/Kilo Code, goose, Devin, Jules, Factory and others.",
    },
    "claude": {
        "name": "Claude Code", "aliases": ["claude-code", "claudecode"],
        "detect": [".claude", "CLAUDE.md"], "bins": ["claude"],
        "pointer": {"CLAUDE.md": "CLAUDE.block.md"},
        "skills": ".claude/skills",
        "agents": {"dir": ".claude/agents", "format": "claude"},
        "mcp": {"file": ".mcp.json", "format": "mcpServers"},
        "hooks": {"file": ".claude/settings.json", "format": "claude"},
        "docs": "https://code.claude.com/docs/en/hooks",
        "notes": ["Prefer the Stratum plugin (/plugin install stratum@stratum); with it, wire `claude-plugin` here instead."],
    },
    "claude-plugin": {
        "name": "Claude Code with the Stratum plugin",
        "pointer": {"CLAUDE.md": "CLAUDE.block.md"},
        "docs": "https://code.claude.com/docs/en/plugins/install",
        "notes": ["Skills, subagents and hooks come from the plugin; only CLAUDE.md is written here."],
    },
    "codex": {
        "name": "OpenAI Codex (CLI, IDE, app)", "aliases": ["openai-codex", "codex-cli"],
        "detect": [".codex"], "bins": ["codex"],
        "agents": {"dir": ".codex/agents", "format": "codex"},
        "mcp": {"file": ".codex/config.toml", "format": "codex"},
        "hooks": {"file": ".codex/hooks.json", "format": "codex"},
        "docs": "https://developers.openai.com/codex/hooks",
        "notes": ["Codex loads a project's .codex/ config, MCP servers and hooks only after you trust the project; "
                  "review and trust the Stratum hooks once with /hooks."],
    },
    "commandcode": {
        "name": "Command Code", "aliases": ["command-code", "command"],
        "detect": [".commandcode"],
        "agents": {"dir": ".commandcode/agents", "format": "commandcode"},
        "mcp": {"file": ".mcp.json", "format": "mcpServers"},
        "hooks": {"file": ".commandcode/settings.json", "format": "commandcode"},
        "docs": "https://commandcode.ai/docs/hooks/reference",
        "notes": ["Command Code reads skills from .agents/skills. Check the MCP server with `cmd mcp list`."],
    },
    "gemini": {
        "name": "Gemini CLI", "aliases": ["gemini-cli"],
        "detect": [".gemini", "GEMINI.md"], "bins": ["gemini"],
        "context_setting": True,
        "mcp": {"file": ".gemini/settings.json", "format": "mcpServers"},
        "hooks": {"file": ".gemini/settings.json", "format": "gemini"},
        "docs": "https://geminicli.com/docs/hooks/",
        "notes": ["Gemini CLI reads skills from .agents/skills and AGENTS.md through context.fileName in .gemini/settings.json."],
    },
    "gemini-extension": {
        "name": "Gemini CLI with the Stratum extension",
        "context_setting": True,
        "mcp": {"file": ".gemini/settings.json", "format": "mcpServers"},
        "docs": "https://geminicli.com/docs/extensions/reference/",
        "notes": ["Skills and hooks come from the extension."],
    },
    "cursor": {
        "name": "Cursor (editor, CLI, cloud agents)", "aliases": ["cursor-agent", "cursor-cli"],
        "detect": [".cursor", ".cursorrules"], "bins": ["cursor-agent"],
        "mcp": {"file": ".cursor/mcp.json", "format": "mcpServers"},
        "hooks": {"file": ".cursor/hooks.json", "format": "cursor"},
        "docs": "https://cursor.com/docs/hooks",
        "notes": ["The Cursor hook guards shell commands (beforeShellExecution); file edits are guarded by the git hook and CI."],
    },
    "copilot": {
        "name": "GitHub Copilot (CLI, cloud agent, VS Code)", "aliases": ["github-copilot", "copilot-cli", "vscode"],
        "detect": [".github/copilot-instructions.md", ".github/agents", ".github/skills", ".vscode/mcp.json"],
        "bins": ["copilot"],
        "pointer": {".github/copilot-instructions.md": "copilot.block.md"},
        "agents": {"dir": ".github/agents", "format": "copilot"},
        "mcp": {"file": ".vscode/mcp.json", "format": "vscode"},
        "docs": "https://docs.github.com/en/copilot/concepts/agents/about-agent-skills",
        "notes": ["Copilot CLI keeps MCP servers in ~/.copilot/mcp-config.json: add Stratum once with /mcp add "
                  "(values from `stratum mcp-config --absolute`)."],
    },
    "puku": {
        "name": "Puku CLI", "aliases": ["puku-cli", "puku.sh"],
        "detect": [".puku-cli"], "bins": ["puku-cli"],
        "skills": ".puku-cli/skills",
        "agents": {"dir": ".puku-cli/agents", "format": "commandcode"},
        "mcp": {"file": ".mcp.json", "format": "mcpServers"},
        "hooks": {"file": ".puku-cli/settings.json", "format": "puku"},
        "docs": "https://puku.sh/docs/puku-cli/hooks",
        "notes": ["Puku's docs name no instructions file, so the SessionStart hook tells it to read AGENTS.md. "
                  "Check the MCP server with `puku-cli mcp list`."],
    },
    "opencode": {
        "name": "OpenCode", "aliases": ["open-code"],
        "detect": [".opencode", "opencode.json", "opencode.jsonc"], "bins": ["opencode"],
        "mcp": {"file": "opencode.json", "format": "opencode"},
        "docs": "https://opencode.ai/docs/mcp-servers/",
    },
    "kiro": {
        "name": "Kiro", "detect": [".kiro"],
        "skills": ".kiro/skills",
        "mcp": {"file": ".kiro/settings/mcp.json", "format": "mcpServers"},
        "docs": "https://kiro.dev/docs/configuration/",
    },
    "windsurf": {
        "name": "Windsurf", "detect": [".windsurf", ".windsurfrules"],
        "docs": "https://docs.windsurf.com/windsurf/cascade/agents-md",
        "notes": ["Windsurf reads AGENTS.md and .agents/skills. Its MCP config is global only "
                  "(~/.codeium/windsurf/mcp_config.json): paste `stratum mcp-config --absolute` there."],
    },
    "cline": {
        "name": "Cline", "detect": [".clinerules"],
        "docs": "https://agents.md",
        "notes": ["Cline reads AGENTS.md. Add the MCP server in Cline's MCP settings with `stratum mcp-config --absolute`."],
    },
    "aider": {
        "name": "Aider", "detect": [".aider.conf.yml"], "bins": ["aider"],
        "aider": True,
        "docs": "https://agents.md",
        "notes": ["Aider has no skills, hooks or MCP: it reads AGENTS.md through `read:` in .aider.conf.yml; "
                  "the git hook and CI enforce the rules."],
    },
}

# Tools that read AGENTS.md and .agents/skills natively need nothing beyond the "agents" profile.
TOOL_ALIASES = {t: "agents" for t in (
    "amp", "antigravity", "zed", "warp", "junie", "roo", "roocode", "kilo", "kilocode", "goose", "devin", "jules",
    "factory", "droid", "augment", "auggie", "trae", "generic", "other", "any")}

# Profiles that replace another one when both are chosen (a plugin/extension supplies the rest).
TOOL_SUPERSEDES = {"claude-plugin": "claude", "gemini-extension": "gemini"}

ENGINE_REL = ".stratum/bin/stratum.py"
_SHELL_TOOLS = {"bash", "powershell", "shell", "shell_command", "run_shell_command", "exec_command", "local_shell",
                "terminal", "run_terminal_cmd", "execute_command"}
_EDIT_TOOLS = {"write", "edit", "multiedit", "notebookedit", "apply_patch", "write_file", "edit_file", "replace",
               "create_file", "str_replace_based_edit_tool", "str_replace_editor", "search_replace", "fileedit",
               "filewrite"}


def tool_profiles(cfg):
    """Built-in profiles plus [adapters.custom.<name>] from config."""
    profs = copy.deepcopy(TOOL_PROFILES)
    for name, c in ((cfg.get("adapters") or {}).get("custom") or {}).items():
        if not isinstance(c, dict):
            continue
        prof = {"name": c.get("name") or name, "custom": True, "docs": c.get("docs", ""),
                "notes": as_list(c.get("notes"))}
        if c.get("instructions"):
            prof["pointer"] = {c["instructions"]: "POINTER.block.md"}
        if c.get("skills"):
            prof["skills"] = c["skills"]
        if c.get("agents_dir"):
            prof["agents"] = {"dir": c["agents_dir"], "format": c.get("agents_format", "markdown")}
        if c.get("mcp_file"):
            prof["mcp"] = {"file": c["mcp_file"], "format": c.get("mcp_format", "mcpServers")}
        if c.get("detect"):
            prof["detect"] = as_list(c["detect"])
        profs[name] = prof
    return profs


def resolve_tool_id(t, profiles):
    t = t.strip().lower()
    if t in profiles:
        return t
    if t in TOOL_ALIASES:
        return TOOL_ALIASES[t]
    for tid, prof in profiles.items():
        if t in prof.get("aliases", []):
            return tid
    return None


def detect_tools(root, profiles=None, use_path=True):
    """{tool id: [reasons]} from repository markers and, optionally, programs on PATH."""
    found = {}
    for tid, prof in (profiles or TOOL_PROFILES).items():
        for m in prof.get("detect", []):
            if (Path(root) / m).exists():
                found.setdefault(tid, []).append(m)
        if use_path:
            for b in prof.get("bins", []):
                if shutil.which(b):
                    found.setdefault(tid, []).append(f"`{b}` on PATH")
    return found


def parse_tools(s, root=None, cfg=None, report=None):
    profiles = tool_profiles(cfg or {})
    if not s:
        return ["agents", "claude"]
    out, unknown = [], []
    for t in [x.strip().lower() for x in s.split(",") if x.strip()]:
        if t == "all":
            out += [k for k, v in TOOL_PROFILES.items() if k not in TOOL_SUPERSEDES]
        elif t == "auto":
            found = detect_tools(root or Path.cwd(), profiles)
            if report is not None:
                report += [f"detected {tid}: {', '.join(r)}" for tid, r in found.items()] or \
                          ["detected no specific tool: AGENTS.md + .agents/skills serve every agent"]
            out += list(found)
        else:
            tid = resolve_tool_id(t, profiles)
            (out if tid else unknown).append(tid or t)
    if unknown:
        raise StratumError(f"unknown tool(s): {', '.join(unknown)}. Run `stratum tools list` (any AGENTS.md tool: "
                           f"use `agents`; something else: `stratum tools custom`).")
    tools = list(dict.fromkeys(["agents"] + out))
    for newer, older in TOOL_SUPERSEDES.items():
        if newer in tools and older in tools:
            tools.remove(older)
            if report is not None:
                report.append(f"{older} skipped: {newer} provides it")
    return tools


def python_command(cfg=None):
    """Interpreter written into MCP configs: [adapters] python, else the first Python 3.9+ found here."""
    want = str(((cfg or {}).get("adapters") or {}).get("python") or "auto").strip()
    if want and want != "auto":
        return want.split()
    for cand in (["python3"], ["python"], ["py", "-3"]):
        if not shutil.which(cand[0]):
            continue
        try:
            r = subprocess.run(cand + ["-c", "import sys;print(sys.version_info>=(3,9))"], capture_output=True,
                               text=True, timeout=15)
        except (OSError, subprocess.SubprocessError):
            continue
        if r.returncode == 0 and r.stdout.strip() == "True":
            return cand
    return ["python3"]


def hook_command(script, args):
    """One command line for sh, bash, Git Bash, PowerShell 7 and cmd. Tries python3, python and the Windows
    launcher in turn. The hook answers in JSON with exit 0, so a missing interpreter or script never blocks
    the agent (exit code 2 would): the final `exit 0` makes the chain fail open, and git/CI still enforce."""
    tail = f'"{script}" {args}'
    return f"python3 {tail} || python {tail} || py -3 {tail} || exit 0"


HOOK_SCRIPT = {
    "claude": "${CLAUDE_PROJECT_DIR}/" + ENGINE_REL,
    "codex": "$(git rev-parse --show-toplevel)/" + ENGINE_REL,
    "commandcode": ENGINE_REL,
    "gemini": ENGINE_REL,
    "cursor": ENGINE_REL,
    "puku": "$(git rev-parse --show-toplevel)/" + ENGINE_REL,
}


def hook_config(fmt, script=None):
    """Hook definitions per tool format: {event: [matcher groups]} (cursor: flat entries)."""
    s = script or HOOK_SCRIPT[fmt]

    def h(event, timeout):
        return {"type": "command", "command": hook_command(s, f"hook {event} --agent {fmt}"), "timeout": timeout}

    if fmt == "claude":
        return {"SessionStart": [{"hooks": [h("session-start", 30)]}],
                "UserPromptSubmit": [{"hooks": [h("prompt", 15)]}],
                "PreToolUse": [{"matcher": "Write|Edit|MultiEdit|NotebookEdit|Bash|PowerShell",
                                "hooks": [h("guard", 15)]}]}
    if fmt == "codex":
        return {"SessionStart": [{"matcher": "startup|resume", "hooks": [h("session-start", 30)]}],
                "UserPromptSubmit": [{"hooks": [h("prompt", 15)]}],
                "PreToolUse": [{"matcher": "Bash|apply_patch|Edit|Write", "hooks": [h("guard", 15)]}]}
    if fmt == "puku":
        return {"SessionStart": [{"hooks": [h("session-start", 30)]}],
                "UserPromptSubmit": [{"hooks": [h("prompt", 15)]}],
                "PreToolUse": [{"matcher": "Bash|FileEdit|FileWrite", "hooks": [h("guard", 15)]}]}
    if fmt == "commandcode":
        return {"SessionStart": [{"hooks": [h("session-start", 30)]}],
                "PreToolUse": [{"matcher": "shell|write|edit", "hooks": [h("guard", 15)]}]}
    if fmt == "gemini":
        def g(event, name, timeout_ms):
            return {"name": name, "type": "command", "command": hook_command(s, f"hook {event} --agent gemini"),
                    "timeout": timeout_ms}
        return {"SessionStart": [{"hooks": [g("session-start", "stratum-context", 30000)]}],
                "BeforeTool": [{"matcher": "write_file|replace|run_shell_command",
                                "hooks": [g("guard", "stratum-guard", 15000)]}]}
    if fmt == "cursor":
        return {"beforeShellExecution": [{"command": hook_command(s, "hook guard --agent cursor")}]}
    raise StratumError(f"unknown hook format {fmt}")


def _is_stratum_hook(h):
    c = str(h.get("command", "")) if isinstance(h, dict) else ""
    return " hook " in c and ("stratum.py" in c or "stratum_hook.py" in c)


def _merge_hook_groups(hooks, wanted, flat=False):
    for event in list(hooks):
        groups = hooks[event] if isinstance(hooks[event], list) else []
        kept = []
        for grp in groups:
            if flat:
                if not _is_stratum_hook(grp):
                    kept.append(grp)
                continue
            if not isinstance(grp, dict) or not isinstance(grp.get("hooks"), list):
                kept.append(grp)
                continue
            rest = [x for x in grp["hooks"] if not _is_stratum_hook(x)]
            if rest:
                kept.append(dict(grp, hooks=rest))
            elif not grp["hooks"]:
                kept.append(grp)
        if kept or event in (wanted or {}):
            hooks[event] = kept
        else:
            del hooks[event]
    for event, groups in (wanted or {}).items():
        hooks.setdefault(event, [])
        hooks[event] += groups


def _rel(p, path):
    try:
        return Path(path).relative_to(p.root).as_posix()
    except ValueError:
        return str(path)


def _prune_json(d):
    for k in ("hooks", "mcpServers", "servers"):
        if d.get(k) == {}:
            del d[k]
    mcp = d.get("mcp")
    if isinstance(mcp, dict):
        if mcp.get("servers") == {}:
            del mcp["servers"]
        if not mcp:
            del d["mcp"]
    if set(d) <= {"version", "$schema"}:
        d.clear()


def edit_json(p, rel, fn, snippet=None, prune=False):
    """Apply fn(data) to a JSON file, keeping everything else. JSONC files are left alone. With prune, empty
    Stratum-related containers are dropped and a file left empty is deleted."""
    path = p.root / rel
    data = {}
    if path.exists() and path.read_text(encoding="utf-8").strip():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except ValueError:
            return (f"{rel}: has comments or is not plain JSON - left unchanged. Add by hand:\n"
                    + json.dumps(snippet if snippet is not None else {}, indent=2))
        if not isinstance(data, dict):
            return f"{rel}: not a JSON object - left unchanged"
    before = json.dumps(data, sort_keys=True)
    fn(data)
    if prune:
        _prune_json(data)
        if not data and path.exists():
            path.unlink()
            _rmdir_empty(path.parent, p.root)
            return f"{rel}: removed (nothing else in it)"
    if json.dumps(data, sort_keys=True) == before:
        return f"{rel}: up to date"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return f"{rel}: updated"


def mcp_entry(fmt, py, script=ENGINE_REL):
    if fmt == "vscode":
        return {"type": "stdio", "command": py[0], "args": py[1:] + [script, "mcp"]}
    if fmt == "opencode":
        return {"type": "local", "command": py + [script, "mcp"]}
    return {"command": py[0], "args": py[1:] + [script, "mcp"]}


def codex_mcp_block(py, script=ENGINE_REL):
    return ("# stratum:begin (managed by `stratum sync`)\n[mcp_servers.stratum]\n"
            f"command = {json.dumps(py[0])}\nargs = {json.dumps(py[1:] + [script, 'mcp'])}\n# stratum:end\n")


def _upsert_marked(path, block, begin="# stratum:begin", end="# stratum:end"):
    text = path.read_text(encoding="utf-8") if path.exists() else ""
    if begin in text and end in text:
        start = text.index(begin)
        stop = text.index(end, start) + len(end)
        if text[stop:stop + 1] == "\n":
            stop += 1
        new = text[:start] + block + text[stop:]
    else:
        new = text.rstrip("\n") + ("\n\n" if text.strip() else "") + block
    if new != text:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(new, encoding="utf-8")
        return "updated"
    return "up to date"


def _remove_marked(path, begin="# stratum:begin", end="# stratum:end"):
    if not path.exists():
        return False
    text = path.read_text(encoding="utf-8")
    if begin not in text or end not in text:
        return False
    start = text.index(begin)
    stop = text.index(end, start) + len(end)
    path.write_text((text[:start].rstrip("\n") + "\n" + text[stop:].lstrip("\n")).lstrip("\n"), encoding="utf-8")
    return True


def write_mcp(p, m, py):
    rel, fmt = m["file"], m["format"]
    if fmt == "codex":
        path = p.root / rel
        text = path.read_text(encoding="utf-8") if path.exists() else ""
        if "[mcp_servers.stratum]" in text and "# stratum:begin" not in text:
            return f"{rel}: already defines [mcp_servers.stratum] by hand - left unchanged"
        return f"{rel}: {_upsert_marked(path, codex_mcp_block(py))} (MCP server)"
    if fmt == "opencode":
        if (p.root / "opencode.jsonc").exists() and not (p.root / rel).exists():
            return ("opencode.jsonc: has comments - add by hand under mcp.servers:\n"
                    + json.dumps({"stratum": mcp_entry("opencode", py)}, indent=2))

        def fn(d):
            d.setdefault("$schema", "https://opencode.ai/config.json")
            mcp = d.setdefault("mcp", {})
            legacy = bool(mcp) and "servers" not in mcp
            if legacy:  # older OpenCode layout: servers directly under "mcp"
                mcp["stratum"] = dict(mcp_entry("opencode", py), enabled=True)
            else:
                mcp.setdefault("servers", {})["stratum"] = mcp_entry("opencode", py)
        return edit_json(p, rel, fn) + " (MCP server)"
    key = "servers" if fmt == "vscode" else "mcpServers"

    def fn(d):
        d.setdefault(key, {})["stratum"] = mcp_entry(fmt, py)
    return edit_json(p, rel, fn, {key: {"stratum": mcp_entry(fmt, py)}}) + " (MCP server)"


def write_hooks(p, h):
    rel, fmt = h["file"], h["format"]
    wanted = hook_config(fmt)

    def fn(d):
        if fmt == "cursor":
            d.setdefault("version", 1)
            _merge_hook_groups(d.setdefault("hooks", {}), wanted, flat=True)
        else:
            _merge_hook_groups(d.setdefault("hooks", {}), wanted)
    return edit_json(p, rel, fn, {"hooks": wanted}) + " (guard + session hooks)"


def unwrite_tool(p, tid, prof, keep_skill_dirs):
    out = []
    h = prof.get("hooks")
    if h and (p.root / h["file"]).exists():
        out.append(edit_json(p, h["file"], lambda d: _merge_hook_groups(d.get("hooks", {}), {},
                                                                        flat=h["format"] == "cursor"), prune=True))
    m = prof.get("mcp")
    if m and (p.root / m["file"]).exists() and not any(
            (o.get("mcp") or {}).get("file") == m["file"] for o in keep_skill_dirs.get("_profiles", [])):
        if m["format"] == "codex":
            if _remove_marked(p.root / m["file"]):
                out.append(f"{m['file']}: Stratum MCP block removed")
        else:
            def fn(d):
                for k in ("mcpServers", "servers"):
                    (d.get(k) or {}).pop("stratum", None)
                mcp = d.get("mcp") or {}
                mcp.pop("stratum", None)
                (mcp.get("servers") or {}).pop("stratum", None)
            out.append(edit_json(p, m["file"], fn, prune=True))
    ag = prof.get("agents")
    if ag and (p.root / ag["dir"]).exists():
        n = 0
        for f in (p.root / ag["dir"]).glob("stratum-*"):
            if f.is_file():
                f.unlink()
                n += 1
        _rmdir_empty(p.root / ag["dir"], p.root)
        out.append(f"{ag['dir']}: removed {n} Stratum role file(s)")
    sd = prof.get("skills")
    if sd and sd not in keep_skill_dirs.get("_dirs", set()) and (p.root / sd).exists():
        n = 0
        for sk in (p.sdir / "skills").iterdir():
            tgt = p.root / sd / sk.name
            if tgt.is_dir():
                shutil.rmtree(tgt)
                n += 1
        _rmdir_empty(p.root / sd, p.root)
        out.append(f"{sd}: removed {n} Stratum skill(s)")
    for target in prof.get("pointer", {}):
        if remove_block(p.root / target):
            out.append(f"{target}: Stratum block removed")
    return out


def _rmdir_empty(d, stop):
    d, stop = Path(d), Path(stop)
    while d != stop and d.is_dir() and not any(d.iterdir()):
        d.rmdir()
        d = d.parent


def remove_block(path):
    if not path.exists():
        return False
    text = path.read_text(encoding="utf-8")
    if BEGIN not in text or END not in text:
        return False
    start, stop = text.index(BEGIN), text.index(END) + len(END)
    rest = (text[:start] + text[stop:]).strip()
    if rest:
        path.write_text(rest + "\n", encoding="utf-8")
    else:
        path.unlink()
    return True


def _frontmatter_and_body(text):
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n(.*)$", text, re.S)
    if not m:
        return {}, text
    meta = {}
    for line in m.group(1).splitlines():
        if ":" in line and not line.startswith((" ", "\t", "-")):
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip().strip('"').strip("'")
    return meta, m.group(2)


def role_file(fmt, name, description, body, source):
    banner = f"managed by Stratum (`stratum sync`): edit .stratum/agents/{source} instead"
    if fmt == "codex":
        instr = f"'''\n{body.strip()}\n'''" if "'''" not in body else json.dumps(body.strip())
        return (f"# {banner}\nname = {json.dumps(name)}\ndescription = {json.dumps(description)}\n"
                f"developer_instructions = {instr}\n")
    head = f"---\nname: {name}\ndescription: {json.dumps(description, ensure_ascii=False)}\n---\n"
    return head + f"<!-- {banner} -->\n\n" + body.strip() + "\n"


def write_agents(p, ag):
    src = p.sdir / "agents"
    if not src.exists():
        return None
    out_dir = p.root / ag["dir"]
    out_dir.mkdir(parents=True, exist_ok=True)
    fmt = ag["format"]
    n = 0
    for role in sorted(src.glob("*.md")):
        if fmt == "claude":
            shutil.copyfile(role, out_dir / f"stratum-{role.stem}.md")
        else:
            meta, body = _frontmatter_and_body(role.read_text(encoding="utf-8"))
            name = meta.get("name") or f"stratum-{role.stem}"
            desc = meta.get("description") or f"Stratum {role.stem} role"
            ext = {"codex": ".toml", "copilot": ".agent.md"}.get(fmt, ".md")
            (out_dir / f"stratum-{role.stem}{ext}").write_text(role_file(fmt, name, desc, body, role.name),
                                                               encoding="utf-8")
        n += 1
    return f"roles -> {ag['dir']} ({n} subagents, {fmt} format)"


def skills_dir_for(cfg, tool, prof):
    override = ((cfg.get("adapters") or {}).get("skills_dirs") or {})
    return override.get(tool) or prof.get("skills")


def gemini_context(p):
    def fn(d):
        ctx = d.setdefault("context", {})
        cur = as_list(ctx.get("fileName")) or ["GEMINI.md"]
        if "AGENTS.md" not in cur:
            cur = ["AGENTS.md"] + cur
        ctx["fileName"] = cur
    out = [edit_json(p, ".gemini/settings.json", fn, {"context": {"fileName": ["AGENTS.md", "GEMINI.md"]}})
           + " (context.fileName loads AGENTS.md)"]
    if remove_block(p.root / "GEMINI.md"):
        out.append("GEMINI.md: old Stratum pointer removed (AGENTS.md now loads directly)")
    return out


def aider_read(p):
    path = p.root / ".aider.conf.yml"
    if not path.exists():
        path.write_text("# Aider reads the Stratum contract on every run\nread:\n  - AGENTS.md\n", encoding="utf-8")
        return ".aider.conf.yml: created (read: AGENTS.md)"
    if "AGENTS.md" in path.read_text(encoding="utf-8"):
        return ".aider.conf.yml: up to date"
    return ".aider.conf.yml: add `AGENTS.md` to its `read:` list by hand (YAML is left untouched)"


def sync_adapters(p: Project, tools, notes=False):
    done = []
    profiles = tool_profiles(p.cfg)
    ad = p.cfg.get("adapters", {})
    py = None
    src = p.sdir / "skills"
    copied = set()
    for tool in tools:
        prof = profiles.get(tool)
        if prof is None:
            done.append(f"{tool}: unknown tool, skipped (see `stratum tools list`)")
            continue
        sd = skills_dir_for(p.cfg, tool, prof)
        if sd and sd not in copied and src.exists():
            for skill in sorted(src.iterdir()):
                if skill.is_dir() and (skill / "SKILL.md").exists():
                    shutil.copytree(skill, p.root / sd / skill.name, dirs_exist_ok=True,
                                    ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
            copied.add(sd)
            done.append(f"skills -> {sd}")
        for target, tpl in prof.get("pointer", {}).items():
            tp = p.sdir / "adapters" / tpl
            if tp.exists():
                upsert_block(p.root / target, tp.read_text(encoding="utf-8"))
                done.append(f"{tool} -> {target}")
        if prof.get("context_setting"):
            done += gemini_context(p)
        if prof.get("aider"):
            done.append(aider_read(p))
        if prof.get("agents"):
            line = write_agents(p, prof["agents"])
            if line:
                done.append(line)
        if prof.get("mcp") and ad.get("mcp", True):
            py = py or python_command(p.cfg)
            done.append(write_mcp(p, prof["mcp"], py))
        if prof.get("hooks") and ad.get("agent_hooks", True):
            done.append(write_hooks(p, prof["hooks"]))
        if notes:
            done += [f"note ({tool}): {n}" for n in prof.get("notes", [])]
    return done


def save_enabled_tools(p, tools):
    (p.sdir / "adapters").mkdir(parents=True, exist_ok=True)
    (p.sdir / "adapters" / "enabled.json").write_text(json.dumps({"tools": tools}, indent=2), encoding="utf-8")


# ----------------------------------------------------------------------------- hooks (runtime)

def _norm_rel(p, path, cwd=None):
    s = str(path).strip().strip('"').strip("'")
    if not s:
        return None
    q = Path(s)
    if not q.is_absolute():
        q = Path(cwd or p.root) / q
    try:
        rq, rr = os.path.normcase(str(q.resolve())), os.path.normcase(str(p.root.resolve()))
    except OSError:
        return None
    if rq == rr or not rq.startswith(rr.rstrip("\\/") + os.sep):
        return None
    return Path(str(q.resolve())[len(str(p.root.resolve())):].lstrip("\\/")).as_posix()


def _edit_paths(ti, tool):
    if not isinstance(ti, dict):
        return []
    paths = [str(ti[k]) for k in ("file_path", "path", "notebook_path", "absolute_path", "filePath", "target_file",
                                   "filename") if isinstance(ti.get(k), str) and ti.get(k)]
    for e in ti.get("edits") or []:
        if isinstance(e, dict) and isinstance(e.get("file_path"), str):
            paths.append(e["file_path"])
    text = ""
    for k in ("command", "patch", "input"):
        if isinstance(ti.get(k), str) and "*** Begin Patch" in ti[k]:
            text = ti[k]
    if text or tool == "apply_patch":
        text = text or str(ti.get("command") or ti.get("patch") or ti.get("input") or "")
        paths += re.findall(r"^\*\*\* (?:Add|Update|Delete) File: (.+?)\s*$", text, re.M)
        paths += re.findall(r"^\*\*\* Move to: (.+?)\s*$", text, re.M)
    return paths


_READ_ONLY = re.compile(r"^\s*(?:cat|type|less|more|head|tail|grep|rg|wc|jq|sort|uniq|git\s+(?:log|diff|show|blame|status)|"
                        r"Get-Content|gc|Select-String|sls)\b", re.I)


def guard_shell(p, cmd):
    if re.search(r"(?:\bstratum(?:\.py)?[\"']?|/stratum)\s+(?:--root[ =]\S+\s+)?(?:approve|reject|supersede)\b", cmd):
        return ("deny", "Approving, rejecting and superseding are human-only. Do not run them and do not post "
                        "`/stratum approve` comments. Give the user the exact command or PR comment instead.")
    if "approvals.jsonl" in cmd and not _READ_ONLY.match(cmd):
        return ("deny", ".stratum/approvals.jsonl is the human approval log. Agents only read it.")
    g = p.cfg.get("guard", {})
    bare = re.sub(r"'[^']*'|\"[^\"]*\"", "''", cmd)  # flags inside quoted messages do not count
    if g.get("block_no_verify", True) and re.search(
            r"\bgit\b[^|;&\n]*\b(?:commit|push|merge|rebase)\b[^|;&\n]*(?:\s--no-verify\b|\s-n(?=\s|$))", bare):
        return ("deny", "Do not skip git hooks (--no-verify): they are the Stratum safety net. Fix what they report.")
    if re.search(r"\bgit\b[^|;&\n]*\bconfig\b[^|;&\n]*\bcore\.hooksPath\b", bare) and ".githooks" not in cmd:
        return ("deny", "Do not change core.hooksPath: the Stratum pre-commit hook lives in .githooks.")
    return None


def guard_paths(p, rels):
    g = p.cfg.get("guard", {})
    for rel in rels:
        if any(path_match(rel, pat) for pat in as_list(g.get("protected"))):
            return ("deny", f"{rel} is written only by humans (`stratum approve` in a terminal, or the PR-comment "
                            f"workflow). Agents never edit it: ask the user to approve instead.")
    for rel in rels:
        if any(path_match(rel, pat) for pat in as_list(g.get("human_owned"))):
            return ("ask", f"{rel} is governance configuration owned by humans. Change it only when the user asked "
                           f"for exactly this edit; otherwise tell them what to change.")
    mode = g.get("scope", "warn")
    if mode in ("warn", "block"):
        item = item_from_branch(p)
        if item and item.type in ("task", "work") and item.status in ("approved", "in-progress", "in-review"):
            globs, bad = scope_violations(p, item, rels)
            if bad and globs:
                return ("deny" if mode == "block" else "warn",
                        f"{', '.join(bad)} is outside the approved scope of {item.id} ({', '.join(globs)}). "
                        f"Do not widen scope silently: stop and raise a change request or a new work item.")
    return None


def guard_check(p, agent, data):
    tool = str(data.get("tool_name") or data.get("toolName") or "")
    disp = str(data.get("tool_display_name") or "").lower()
    ti = data.get("tool_input") if "tool_input" in data else data.get("toolInput", {})
    if agent == "cursor" and not tool and isinstance(data.get("command"), str):
        tool, ti = "shell", {"command": data["command"]}
    low = tool.lower()
    if low in _SHELL_TOOLS or disp == "shell":
        cmd = ti.get("command") if isinstance(ti, dict) else ti
        if isinstance(cmd, list):
            cmd = " ".join(map(str, cmd))
        cmd = str(cmd or "")
        if isinstance(ti, dict) and isinstance(ti.get("args"), list):
            cmd += " " + " ".join(map(str, ti["args"]))
        return guard_shell(p, cmd)
    if low in _EDIT_TOOLS or disp in ("write", "edit"):
        rels = [r for r in (_norm_rel(p, x, data.get("cwd")) for x in _edit_paths(ti, low)) if r]
        return guard_paths(p, rels) if rels else None
    return None


def emit_context(agent, event, text):
    if not text or agent == "cursor":
        return ""
    if agent == "puku" and event == "SessionStart":
        text = ("Before anything else, read AGENTS.md at the repository root and follow it for this whole session "
                "(Puku CLI does not load it by itself).\n" + text)
    return json.dumps({"hookSpecificOutput": {"hookEventName": event, "additionalContext": text[:9500]}},
                      ensure_ascii=False)


def emit_guard(agent, verdict):
    decision, reason = verdict
    reason = "[Stratum] " + reason
    if decision == "warn":
        if agent == "claude":
            return json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "additionalContext": reason}})
        return ""
    if agent == "gemini":
        return json.dumps({"decision": "deny", "reason": reason})
    if agent == "puku":
        return json.dumps({"decision": "block", "reason": reason,
                           "hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                                  "permissionDecisionReason": reason}})
    if agent == "cursor":
        return json.dumps({"permission": decision, "user_message": reason, "agent_message": reason})
    if decision == "ask" and agent != "claude":
        decision, reason = "deny", reason + " (Ask the user to make or confirm this change.)"
    return json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": decision,
                                              "permissionDecisionReason": reason}})


def session_brief(p, limit=6000):
    lang = p.cfg["language"]
    lines = [f"[Stratum {VERSION}] This repository follows the Stratum workflow. AGENTS.md is the contract and "
             f".stratum/WORKFLOW.md the process. Route every request yourself (skill stratum-router); the user "
             f"never has to name a command.",
             f"Language: discussion={lang['discussion']}, documents={lang['documents']}, "
             f"technical terms in English={lang['keep_terms_in_english']}."]
    item = item_from_branch(p)
    if item:
        lines.append(f"Current branch belongs to {item.label()} [{item.status}]; scope: "
                     f"{', '.join(as_list(item.get('scope'))) or '(not declared)'}.")
    pending = [d for d in p.docs if d.status == "proposed"]
    if pending:
        more = f" (+{len(pending) - 15} more)" if len(pending) > 15 else ""
        lines.append("Waiting for HUMAN approval - summarise and give the exact `stratum approve <ID>` command; never "
                     "approve yourself: " + ", ".join(d.id for d in pending[:15]) + more)
    oq = [q for q in p.of_type("question") if q.status == "open"]
    if oq:
        lines.append("Open questions (ask the user, record answers): " + "; ".join(q.label() for q in oq[:8]))
    work = [w for w in p.of_type("work") if w.status not in RETIRED | {"done"}]
    if work:
        lines.append("Work in flight: " + "; ".join(f"{w.id} {w.title} [{w.kind}, {w.status}]" for w in work[:8]))
    frozen = p.frozen_services()
    if frozen:
        lines.append("Error budget exhausted, feature work frozen: " + ", ".join(frozen))
    for layer in range(0, 5):
        reasons = gate_check(p, layer)
        if reasons:
            lines.append(f"Earliest open layer: {layer} {LAYERS[layer]} ({len(reasons)} item(s)) -> skill {LAYER_SKILL[layer]}.")
            break
    wm = p.sdir / "memory" / "working.md"
    if wm.exists():
        clean = re.sub(r"<!--.*?-->", "", wm.read_text(encoding="utf-8"), flags=re.S)
        body = "\n".join(x for x in clean.splitlines() if x.strip() and not x.startswith("#"))[:700]
        if body:
            lines.append("Working memory (.stratum/memory/working.md):\n" + body)
    lines.append("Hard rules: never run `stratum approve/reject/supersede` or edit .stratum/approvals.jsonl; "
                 "no code outside an approved task's scope; ask instead of guessing; change approved documents "
                 "only through a change request. Detail: `python3 .stratum/bin/stratum.py next`.")
    text = "\n".join(lines)
    return text if len(text) <= limit else text[:limit - 20] + "\n[...truncated]"


def prompt_hint(p, prompt):
    if not prompt or not prompt.strip():
        return ""
    r = route_message(p, prompt)
    if not r["ranked"] and not r["ids"] and not r["questions"]:
        return ""
    out = []
    if r["ranked"]:
        _, intent, spec, hits = r["ranked"][0]
        kind = f", work kind {spec['kind']}" if spec.get("kind") else ""
        target = "approval given in chat" if intent == "approval" else f"{intent} -> skill {spec['skill']}{kind}"
        out.append(f"[Stratum router] likely intent: {target} "
                   f"(confidence {r['confidence']}; signals: {', '.join(hits[:4])}).")
        if r["confidence"] == "low" and len(r["ranked"]) > 1:
            out.append(f"Alternative: {r['ranked'][1][1]} -> {r['ranked'][1][2]['skill']}. Ask one short question "
                       f"offering both readings before doing work.")
        elif r["confidence"] == "medium":
            out.append("State your reading in one line so the user can correct it.")
        if intent == "approval":
            out.append("Chat approval is not recorded: give the exact `stratum approve <ID>` command or the "
                       "`/stratum approve <ID>` PR comment for the proposed IDs.")
    known = [i for i in r["ids"] if i in p.by_id]
    if known:
        out.append("Mentioned: " + "; ".join(p.by_id[i].label() + f" [{p.by_id[i].status}]" for i in known[:6]))
    if r["questions"]:
        out.append("This message may answer open question(s) " + ", ".join(q.id for q in r["questions"])
                   + ": confirm, record the answer, set it answered.")
    return "\n".join(out)


def run_hook(args):
    """Entry for `stratum hook`. Never fails the agent's action because of Stratum itself: always exit 0."""
    try:
        raw = "" if sys.stdin is None or sys.stdin.isatty() else sys.stdin.read()
        data = json.loads(raw) if raw.strip() else {}
        if not isinstance(data, dict):
            data = {}
    except Exception:
        data = {}
    try:
        p = Project(args.root or _script_root())
        agent = args.agent
        if args.event == "session-start":
            out = emit_context(agent, "SessionStart", session_brief(p))
        elif args.event == "prompt":
            prompt = data.get("prompt") or data.get("user_prompt") or data.get("message") or ""
            out = emit_context(agent, "UserPromptSubmit", prompt_hint(p, str(prompt)))
        else:
            verdict = guard_check(p, agent, data)
            out = emit_guard(agent, verdict) if verdict else ""
        if out:
            sys.stdout.write(out + "\n")
    except Exception as e:  # noqa: BLE001 - a broken hook must not block the agent
        eprint(f"stratum hook ({args.event}): {e}")
    return 0


def _script_root():
    here = Path(__file__).resolve().parents[2]
    return str(here) if (here / ".stratum").is_dir() else None


# ----------------------------------------------------------------------------- commands

def _tool_wiring(prof):
    parts = []
    if prof.get("pointer"):
        parts.append("pointer " + ", ".join(prof["pointer"]))
    if prof.get("context_setting"):
        parts.append("AGENTS.md via settings")
    if prof.get("aider"):
        parts.append(".aider.conf.yml read")
    if prof.get("skills"):
        parts.append("skills " + prof["skills"])
    if prof.get("agents"):
        parts.append("subagents " + prof["agents"]["dir"])
    if prof.get("mcp"):
        parts.append("MCP " + prof["mcp"]["file"])
    if prof.get("hooks"):
        parts.append("hooks " + prof["hooks"]["file"])
    return parts or ["AGENTS.md + .agents/skills (nothing extra)"]


def cmd_tools(p, a):
    profiles = tool_profiles(p.cfg)
    enabled = p.enabled_tools()
    action = a.action or "list"
    if action == "list":
        found = detect_tools(p.root, profiles)
        if a.json:
            print(json.dumps({"verified": TOOLS_VERIFIED, "aliases": TOOL_ALIASES, "tools": [
                {"id": tid, "name": pr["name"], "aliases": pr.get("aliases", []), "wiring": _tool_wiring(pr),
                 "docs": pr.get("docs", ""), "notes": pr.get("notes", []), "enabled": tid in enabled,
                 "detected": found.get(tid, []), "custom": bool(pr.get("custom"))} for tid, pr in profiles.items()]},
                indent=2, ensure_ascii=False))
            return 0
        print(f"AI tools Stratum wires (checked against each tool's docs on {TOOLS_VERIFIED}).")
        print("  * = enabled in this repository, + = detected here\n")
        for tid, pr in profiles.items():
            mark = ("*" if tid in enabled else " ") + ("+" if tid in found else " ")
            print(f"{mark} {tid:17} {pr['name']}")
            print(f"     {'; '.join(_tool_wiring(pr))}")
        print("\nAlso fine with plain `agents`: " + ", ".join(sorted(TOOL_ALIASES)))
        print("Add a tool: `stratum tools add <id>`. Unknown tool: `stratum tools custom <name> ...`, "
              "`stratum mcp-config`, `stratum prompt`.")
        return 0
    if action == "detect":
        found = detect_tools(p.root, profiles, use_path=not a.repo_only)
        if not found:
            print("No tool-specific files or programs found. AGENTS.md + .agents/skills serve every agent.")
        for tid, why in found.items():
            print(f"{tid:17} {profiles[tid]['name']:42} {', '.join(why)}" + ("   (enabled)" if tid in enabled else ""))
        return 0
    if action in ("add", "remove"):
        if not a.ids:
            raise StratumError(f"usage: stratum tools {action} <tool id> [...]")
        report = []
        ids = parse_tools(",".join(a.ids), p.root, p.cfg, report)
        ids = [i for i in ids if i != "agents" or "agents" in [x.lower() for x in a.ids]]
        for line in report:
            print(line)
        if action == "add":
            tools = list(dict.fromkeys(enabled + ids))
            for newer, older in TOOL_SUPERSEDES.items():
                if newer in tools and older in tools:
                    tools.remove(older)
                    keep = {"_dirs": _kept_skill_dirs(p, tools, profiles),
                            "_profiles": [profiles[t] for t in tools if t in profiles]}
                    for line in unwrite_tool(p, older, profiles[older], keep):
                        print(line)
            save_enabled_tools(p, tools)
            for line in sync_adapters(p, [i for i in ids if i in tools], notes=True):
                print(line)
        else:
            tools = [t for t in enabled if t not in ids]
            if "agents" not in tools:
                tools.insert(0, "agents")
            save_enabled_tools(p, tools)
            keep = {"_dirs": _kept_skill_dirs(p, tools, profiles), "_profiles": [profiles[t] for t in tools if t in profiles]}
            for tid in ids:
                if tid == "agents":
                    print("agents stays: AGENTS.md and .agents/skills are the shared base")
                    continue
                for line in unwrite_tool(p, tid, profiles[tid], keep):
                    print(line)
        print("Enabled tools: " + ", ".join(tools))
        return 0
    if action == "custom":
        name = (a.ids or [None])[0]
        if not name or not re.fullmatch(r"[a-z][a-z0-9-]*", name):
            raise StratumError("usage: stratum tools custom <name> [--instructions FILE] [--skills DIR] "
                               "[--agents-dir DIR --agents-format claude|codex|commandcode|copilot|markdown] "
                               "[--mcp-file FILE --mcp-format mcpServers|vscode|codex|opencode] (name: lowercase)")
        cfgp = p.sdir / "config.toml"
        text = cfgp.read_text(encoding="utf-8") if cfgp.exists() else ""
        if re.search(rf"^\[adapters\.custom\.{re.escape(name)}\]", text, re.M):
            raise StratumError(f"[adapters.custom.{name}] already exists in .stratum/config.toml - edit it there")
        keys = [("instructions", a.instructions), ("skills", a.skills), ("agents_dir", a.agents_dir),
                ("agents_format", a.agents_format), ("mcp_file", a.mcp_file), ("mcp_format", a.mcp_format)]
        body = "".join(f"{k} = {json.dumps(v)}\n" for k, v in keys if v)
        if not body:
            raise StratumError("give at least one of --instructions, --skills, --agents-dir, --mcp-file")
        cfgp.write_text(text.rstrip("\n") + f"\n\n[adapters.custom.{name}]\n# added by `stratum tools custom`\n{body}",
                        encoding="utf-8")
        p.cfg = load_config(p.root)
        tools = list(dict.fromkeys(enabled + [name]))
        save_enabled_tools(p, tools)
        print(f".stratum/config.toml: [adapters.custom.{name}] added")
        for line in sync_adapters(p, [name], notes=True):
            print(line)
        return 0
    raise StratumError(f"unknown action {action}")


def _kept_skill_dirs(p, tools, profiles):
    return {skills_dir_for(p.cfg, t, profiles[t]) for t in tools if t in profiles} - {None}


MCP_FORMATS = {"json": "mcpServers", "mcpservers": "mcpServers", "claude": "mcpServers", "cursor": "mcpServers",
               "gemini": "mcpServers", "kiro": "mcpServers", "commandcode": "mcpServers", "windsurf": "mcpServers",
               "cline": "mcpServers", "copilot-cli": "mcpServers", "vscode": "vscode", "copilot": "vscode",
               "codex": "codex", "toml": "codex", "opencode": "opencode"}


def cmd_mcp_config(p, a):
    fmt = MCP_FORMATS.get((a.format or "json").lower())
    if not fmt:
        raise StratumError(f"unknown format {a.format}. Known: {', '.join(sorted(MCP_FORMATS))}")
    py = a.python.split() if a.python else python_command(p.cfg)
    script = str((p.sdir / "bin" / "stratum.py").resolve()) if a.absolute else ENGINE_REL
    if fmt == "codex":
        print(codex_mcp_block(py, script), end="")
    elif fmt == "opencode":
        print(json.dumps({"$schema": "https://opencode.ai/config.json",
                          "mcp": {"servers": {"stratum": mcp_entry("opencode", py, script)}}}, indent=2))
    else:
        key = "servers" if fmt == "vscode" else "mcpServers"
        print(json.dumps({key: {"stratum": mcp_entry(fmt, py, script)}}, indent=2))
    if not a.absolute:
        eprint("(relative path: start the tool at the repository root, or use --absolute for global MCP configs)")
    return 0


def cmd_prompt(p, a):
    blk = p.sdir / "adapters" / "AGENTS.block.md"
    out = ["You are working in a repository that uses the Stratum workflow. Follow these instructions for the whole "
           "conversation.", ""]
    if blk.exists():
        out.append(blk.read_text(encoding="utf-8").strip())
    if not a.no_status:
        out += ["", "## Current state", session_brief(p)]
    out += ["", "## If you cannot run commands or edit files",
            "Tell me the exact command or file change, one at a time, and I will run it and paste the output back. "
            "Never assume a command succeeded without its output."]
    print("\n".join(out))
    return 0


def _doctor_checks(p):
    res = []

    def add(level, check, detail=""):
        res.append((level, check, detail))
    v = sys.version_info
    add("ok" if v >= (3, 9) else "fail", "Python", f"{v.major}.{v.minor}.{v.micro} running this command")
    found = [n for n in ("python3", "python", "py") if shutil.which(n)]
    add("ok" if found else "warn", "Interpreters on PATH", ", ".join(found) or "none (hooks and MCP need one)")
    viol = p.cfg.get("_policy_violations") or []
    add("fail" if viol else "ok", "Config and org policy",
        "; ".join(f"{k} locked to {v!r}, local {c!r}" for k, v, c in viol) or ".stratum/config.toml parsed")
    agents_md = p.root / "AGENTS.md"
    add("ok" if agents_md.exists() and BEGIN in agents_md.read_text(encoding="utf-8") else "fail",
        "AGENTS.md contract", "Stratum block present" if agents_md.exists() else "missing: run `stratum init`")
    bad = 0
    ap = p.sdir / "approvals.jsonl"
    if ap.exists():
        for line in ap.read_text(encoding="utf-8").splitlines():
            if line.strip():
                try:
                    json.loads(line)
                except ValueError:
                    bad += 1
    add("fail" if bad else "ok", "Approval log", f"{bad} unreadable line(s)" if bad else "readable")
    ga = p.root / ".gitattributes"
    add("ok" if ga.exists() and "approvals.jsonl merge=union" in ga.read_text(encoding="utf-8") else "warn",
        "Union merge for approvals", ".gitattributes")
    if is_git(p.root):
        hp = (git(p.root, "config", "core.hooksPath") or "").strip()
        ok = hp == ".githooks" and (p.root / ".githooks" / "pre-commit").exists()
        add("ok" if ok else "warn", "git pre-commit hook",
            "active" if ok else "not active: `stratum init --hooks` (works for every AI tool)")
    else:
        add("warn", "git", "not a git repository: hooks, scope and PR checks need git")
    ci = (p.root / ".github" / "workflows" / "stratum.yml").exists() or (
        (p.root / ".gitlab-ci.yml").exists() and "stratum" in (p.root / ".gitlab-ci.yml").read_text(encoding="utf-8"))
    add("ok" if ci else "warn", "CI checks", "present" if ci else "missing: `stratum init --ci github|gitlab`")
    co = [x for x in (p.root / "CODEOWNERS", p.root / ".github" / "CODEOWNERS", p.root / "docs" / "CODEOWNERS") if x.exists()]
    add("ok" if co and any(".stratum" in x.read_text(encoding="utf-8") for x in co) else "warn", "CODEOWNERS",
        "protects .stratum/" if co else "missing: see .stratum/adapters/CODEOWNERS.example")
    profiles = tool_profiles(p.cfg)
    enabled = p.enabled_tools()
    for newer, older in TOOL_SUPERSEDES.items():
        if newer in enabled and older in enabled:
            add("warn", f"Tools {older} + {newer}", f"duplicate skills/hooks: `stratum tools remove {older}`")
    for tid in enabled:
        prof = profiles.get(tid)
        if not prof:
            add("warn", f"Tool {tid}", "unknown profile (removed from config?)")
            continue
        missing = []
        for target in prof.get("pointer", {}):
            f = p.root / target
            if not f.exists() or BEGIN not in f.read_text(encoding="utf-8"):
                missing.append(target)
        sd = skills_dir_for(p.cfg, tid, prof)
        if sd:
            for sk in (p.sdir / "skills").glob("*/SKILL.md"):
                tgt = p.root / sd / sk.parent.name / "SKILL.md"
                if not tgt.exists() or tgt.read_bytes() != sk.read_bytes():
                    missing.append(f"{sd} (out of date)")
                    break
        for key, needle in (("mcp", "stratum"), ("hooks", "stratum.py")):
            spec = prof.get(key)
            if spec and not (key == "hooks" and not p.cfg.get("adapters", {}).get("agent_hooks", True)):
                f = p.root / spec["file"]
                if not f.exists() or needle not in f.read_text(encoding="utf-8"):
                    missing.append(spec["file"])
        if prof.get("agents") and not list((p.root / prof["agents"]["dir"]).glob("stratum-*")):
            missing.append(prof["agents"]["dir"])
        add("warn" if missing else "ok", f"Tool {tid}",
            ("missing: " + ", ".join(dict.fromkeys(missing)) + " - run `stratum sync`") if missing else prof["name"])
    errs = [i for i in run_lint(p) if i.level == "error"]
    add("warn" if errs else "ok", "Documents", f"{len(errs)} lint error(s): `stratum lint`" if errs else "lint clean")
    return res


def cmd_doctor(p, a):
    res = _doctor_checks(p)
    if a.json:
        print(json.dumps([{"level": l, "check": c, "detail": d} for l, c, d in res], indent=2, ensure_ascii=False))
    else:
        sym = {"ok": "OK  ", "warn": "WARN", "fail": "FAIL"}
        print(f"Stratum {VERSION} doctor - {p.root}")
        for l, c, d in res:
            print(f"  {sym[l]}  {c:28} {d}")
        n_fail = sum(1 for r in res if r[0] == "fail")
        n_warn = sum(1 for r in res if r[0] == "warn")
        print(f"\n{n_fail} failing, {n_warn} warning(s).")
    return 1 if any(r[0] == "fail" for r in res) else 0


# =====================================================================================
# 0.5: scopes (product / platform / domain / component / module), the 16-stage lifecycle,
# shaping (horizons, elicitation, decision briefs, assumptions, readiness) and test-first rounds
# =====================================================================================

VALIDATION_KINDS = ("spec", "code", "doc-review", "walkthrough", "test-first")

LIFECYCLE = [
    # (number, phase, stage, scope, document types)
    (1, "Discover", "Product strategy & discovery", "product", ["strategy"]),
    (2, "Discover", "Research & problem analysis", "product", ["research", "elicitation"]),
    (3, "Discover", "Product vision & definition", "product", ["vision", "goal", "persona"]),
    (4, "Discover", "Feasibility & risk assessment", "product", ["analysis", "risk", "assumption"]),
    (5, "Define", "Requirements engineering", "product/component", ["capability", "requirement", "nfr"]),
    (6, "Define", "Scope & release planning", "product", ["release-plan"]),
    (7, "Design", "System architecture & technical design", "platform/domain/component",
     ["domain", "service", "architecture", "adr", "contract", "slo"]),
    (8, "Design", "UX/UI & interaction design", "component", ["ux-flow"]),
    (9, "Build", "Development planning & task orchestration", "component", ["xchange", "readiness", "work", "task"]),
    (10, "Build", "Agentic implementation", "component", ["validation"]),
    (11, "Build", "Verification & quality engineering", "component", ["test-plan"]),
    (12, "Build", "Integration & system validation", "domain/product", ["integration"]),
    (13, "Run & evolve", "Release & deployment", "component", ["release"]),
    (14, "Run & evolve", "Operations & monitoring", "component", ["runbook", "incident"]),
    (15, "Run & evolve", "Continuous improvement & evolution", "product", ["outcome", "retro", "change"]),
    (16, "Everywhere", "Knowledge & governance", "all", ["constitution", "waiver", "question"]),
]

COMPONENT_SUBDIR = {
    "requirement": "requirements", "nfr": "nfr", "adr": "decisions", "architecture": "architecture",
    "slo": "reliability", "contract": "contracts", "ux-flow": "ux", "work": "work", "task": "tasks",
    "validation": "validations", "test-plan": "tests", "readiness": "readiness", "release": "releases",
    "runbook": "runbooks", "incident": "incidents", "question": "questions", "change": "changes",
    "assumption": "assumptions", "analysis": "analysis", "risk": "risks", "integration": "integration",
    "elicitation": "elicitation", "capability": "capabilities",
}
PRODUCT_SUBDIR = {
    "strategy": "strategy", "research": "research", "vision": "vision", "goal": "vision/goals",
    "persona": "vision/personas", "analysis": "feasibility", "capability": "capabilities",
    "requirement": "requirements", "nfr": "nfr", "risk": "risks", "release-plan": "releases",
    "xchange": "changes", "initiative": "initiatives", "outcome": "outcomes", "retro": "outcomes/retros",
    "elicitation": "elicitation", "assumption": "assumptions", "question": "questions", "change": "changes",
    "work": "work", "task": "tasks", "validation": "validations", "readiness": "readiness", "test-plan": "tests",
    "integration": "integration", "adr": "decisions", "architecture": "architecture", "slo": "reliability",
    "contract": "contracts", "ux-flow": "ux", "release": "releases", "runbook": "runbooks", "incident": "incidents",
}
PLATFORM_SUBDIR = {"adr": "decisions", "architecture": "architecture", "nfr": "standards", "contract": "contracts",
                   "runbook": "runbooks", "slo": "reliability", "service": "components", "waiver": "waivers"}
GOVERNANCE_SUBDIR = {"constitution": "", "waiver": "waivers"}


def scoped(p):
    return str((p.cfg.get("layout") or {}).get("mode", "by-type")).lower() == "scoped"


def component_root_of(path, docs_root):
    """The component (or module) folder a document lives in, or None (scoped layout)."""
    try:
        parts = Path(path).resolve().relative_to(Path(docs_root).resolve()).parts
    except ValueError:
        return None
    if "components" not in parts:
        return None
    i = parts.index("components")
    if i + 1 >= len(parts) - 1:
        return None
    root = Path(docs_root).joinpath(*parts[:i + 2])
    rest = parts[i + 2:]
    if len(rest) >= 3 and rest[0] == "modules":
        root = root / "modules" / rest[1]
    return root


def domain_root_of(path, docs_root):
    try:
        parts = Path(path).resolve().relative_to(Path(docs_root).resolve()).parts
    except ValueError:
        return None
    if "domains" in parts and parts.index("domains") + 1 < len(parts) - 1:
        i = parts.index("domains")
        return Path(docs_root).joinpath(*parts[:i + 2])
    return None


def components(p):
    return [d for d in p.of_type("service") if d.status not in RETIRED]


def find_component(p, ref):
    ref_l = str(ref).strip().lower()
    for d in p.of_type("service"):
        names = {d.id.lower(), str(d.get("name") or "").lower(), slugify(d.title, 40), d.path.parent.name.lower()}
        if ref_l in names:
            return d
    known = ", ".join(sorted(str(d.get("name") or d.path.parent.name) for d in p.of_type("service"))) or "none yet"
    raise StratumError(f"unknown component '{ref}'. Components: {known}. Create one with "
                       f"`stratum new component \"Name\" [--domain D]`.")


def target_path(p, t, did, slug, a, traces=()):
    fname = did + (f"-{slug}" if slug else "") + ".md"
    if not scoped(p):
        return p.docs_root / TYPES[t]["dir"] / fname
    root = p.docs_root
    comp_arg, dom_arg = getattr(a, "component", None), getattr(a, "domain", None)
    module, platform = getattr(a, "module", None), getattr(a, "platform", False)
    if t in GOVERNANCE_SUBDIR and not comp_arg:
        return root / "governance" / GOVERNANCE_SUBDIR[t] / fname
    if t == "domain":
        return root / "domains" / (getattr(a, "name", None) or slugify(a.title, 40)) / fname
    if t == "service":
        name = getattr(a, "name", None) or slugify(a.title, 40)
        if platform:
            return root / "platform" / "components" / name / fname
        base = root / "domains" / slugify(dom_arg, 40) / "components" if dom_arg else root / "components"
        return base / name / fname
    if platform:
        return root / "platform" / PLATFORM_SUBDIR.get(t, t) / fname
    comp = None
    if comp_arg:
        comp = find_component(p, comp_arg).path.parent
    else:
        for x in traces:
            d = p.by_id.get(x)
            if d is not None:
                comp = component_root_of(d.path, root) or (d.path.parent if d.type == "service" and
                                                            component_root_of(d.path, root) is None and
                                                            "components" in d.path.parts else None)
                if comp:
                    break
    if comp is not None:
        if module:
            comp = comp / "modules" / slugify(module, 40)
        return comp / COMPONENT_SUBDIR.get(t, t) / fname
    if dom_arg:
        return root / "domains" / slugify(dom_arg, 40) / COMPONENT_SUBDIR.get(t, t) / fname
    return root / "product" / PRODUCT_SUBDIR.get(t, t) / fname


# ----------------------------------------------------------------------------- lifecycle and map

def cmd_lifecycle(p, a):
    comp = find_component(p, a.component).path.parent if a.component else None
    docs = [d for d in p.docs if comp is None or str(d.path).startswith(str(comp))]
    title = f"component {a.component}" if comp else p.cfg["project"]["name"]
    print(f"Lifecycle - {title} (16 stages, 5 phases)\n")
    phase = None
    for n, ph, stage, scope, types in LIFECYCLE:
        if ph != phase:
            print(f"{ph}")
            phase = ph
        ds = [d for d in docs if d.type in types]
        appr = sum(1 for d in ds if p.is_approved(d) or d.status in ("final", "done", "resolved", "closed"))
        mark = "-" if not ds else ("done" if appr == len(ds) else f"{appr}/{len(ds)}")
        print(f"  {n:2}. {stage:44} {scope:26} {mark:6} {', '.join(types)}")
    print("\nEach work kind walks only the stages it needs (stratum-work skill); profiles decide what is mandatory.")
    return 0


def cap_horizon(p, d):
    h = d.horizon
    if not h and d.type in ("requirement", "nfr", "ux-flow"):
        for t in d.traces:
            u = p.by_id.get(t)
            if u is not None and u.type == "capability" and u.horizon:
                return u.horizon
    return h


def cmd_map(p, a):
    hz = p.cfg["quality"]["horizons"]
    caps = [c for c in p.live("capability")]
    if a.json:
        print(json.dumps([{"id": c.id, "title": c.title, "horizon": c.horizon or "unset", "status": c.status,
                           "depends_on": as_list(c.get("depends_on")),
                           "runway": [x.id for x in runway_docs(p, c)]} for c in caps], indent=2))
        return 0
    print(f"Capability map - {p.cfg['project']['name']}\n")
    for h in hz + ["unset"]:
        group = [c for c in caps if (c.horizon or "unset") == h]
        if not group:
            continue
        print(f"{h.upper()}")
        for c in group:
            deps = as_list(c.get("depends_on"))
            fr = len(p.downstream(c.id, ("requirement",)))
            run = ", ".join(x.id for x in runway_docs(p, c)) if h not in ("now", "unset") else ""
            print(f"  {c.id:10} {c.title[:44]:44} [{c.status}]  FRs: {fr}"
                  + (f"  depends on: {', '.join(deps)}" if deps else "")
                  + (f"  runway: {run}" if run else ("  runway: none" if h in ("next", "later") else "")))
        print()
    print("now = build in this release; next/later = design must not block them (runway); someday = recorded only.")
    return 0


def runway_docs(p, cap):
    """ADRs/architecture that consider a later capability (by trace, `runway:` field or mention in the body)."""
    out = []
    for d in p.live("adr", "architecture"):
        if cap.id in d.traces or cap.id in as_list(d.get("runway")) or re.search(rf"\b{re.escape(cap.id)}\b", d.body):
            out.append(d)
    return out


# ----------------------------------------------------------------------------- impact --what-if

def what_if(p, d):
    ids = p.closure(d.id, "down")
    docs = [p.by_id[x] for x in ids if x in p.by_id]
    print(f"What if {d.label()} changes?\n")
    print(f"  {d.id}: its approval becomes stale; it needs a change request (CR) and a new approval.\n")
    groups = [
        ("Decisions and design to revisit", ("adr", "architecture", "contract", "ux-flow", "slo", "service")),
        ("Requirements below it", ("requirement", "nfr", "capability")),
        ("Work, tests and readiness to re-check", ("work", "task", "test-plan", "readiness", "integration",
                                                   "validation", "xchange")),
        ("Releases and operations", ("release", "runbook", "incident", "release-plan")),
        ("Other", None),
    ]
    used = set()
    for title, types in groups:
        sel = [x for x in docs if x.id not in used and (types is None or x.type in types)]
        if not sel:
            continue
        print(f"{title}:")
        for x in sel:
            used.add(x.id)
            flag = "re-approve" if p.is_approved(x) and p.approval_required(x) else "update"
            print(f"  [{flag:10}] {x.id:12} {x.type:12} {x.status:12} {x.title}")
        print()
    comps = {}
    for x in [d] + docs:
        root = component_root_of(x.path, p.docs_root)
        if root is not None:
            owner = ""
            for c in p.of_type("service"):
                if c.path.parent == root or root.is_relative_to(c.path.parent):
                    owner = str(c.get("owner") or "")
            comps[root.relative_to(p.root).as_posix()] = owner
        elif x.type == "service":
            comps[x.path.parent.relative_to(p.root).as_posix()] = str(x.get("owner") or "")
    if comps:
        print("Components affected (owners to notify):")
        for c, o in sorted(comps.items()):
            print(f"  {c}  owner: {o or '(none)'}")
        print()
    asm = [x for x in p.of_type("assumption") if d.id in x.traces or x.id in d.traces]
    if asm:
        print("Assumptions involved: " + ", ".join(f"{x.id} [{x.status}]" for x in asm))
    print(f"Total: {len(docs)} downstream document(s). Nothing was changed.")
    return 0


# ----------------------------------------------------------------------------- codeowners and migrate

def cmd_codeowners(p, a):
    lines = ["# Generated by `stratum codeowners` from domain/component owners. Review before committing.",
             f"/{p.cfg['project'].get('docs_root', 'docs')}/governance/  {a.governance}" if a.governance else None,
             "/.stratum/  " + a.governance if a.governance else None]
    for dom in p.of_type("domain"):
        if dom.get("owner"):
            lines.append(f"/{dom.path.parent.relative_to(p.root).as_posix()}/  {_handle(dom.get('owner'))}")
    for c in p.of_type("service"):
        own = c.get("owner")
        if not own:
            continue
        lines.append(f"/{c.path.parent.relative_to(p.root).as_posix()}/  {_handle(own)}")
        for cp in as_list(c.get("code_paths")):
            if "{{" in cp:
                continue
            lines.append(f"/{cp.rstrip('*').rstrip('/')}/  {_handle(own)}")
    text = "\n".join(x for x in lines if x) + "\n"
    if a.write:
        out = p.root / ".github" / "CODEOWNERS"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text, encoding="utf-8")
        print(f"{out.relative_to(p.root).as_posix()} written")
    else:
        print(text, end="")
    return 0


def _handle(owner):
    o = str(owner).strip()
    return o if o.startswith("@") else "@" + o


def component_for(p, d, memo, depth=0):
    """Which component a by-type document belongs to (for `migrate layout`)."""
    if d.id in memo:
        return memo[d.id]
    memo[d.id] = None
    res = None
    if d.type == "service":
        res = d
    elif depth < 6 and d.type not in ("capability", "vision", "goal", "persona", "strategy", "research",
                                      "release-plan", "constitution", "waiver", "domain", "xchange", "initiative"):
        svcs = [p.by_id[t] for t in d.traces if t in p.by_id and p.by_id[t].type == "service"]
        if len(svcs) == 1:
            res = svcs[0]
        if res is None:
            down = [x for x in p.downstream(d.id, ("service",))]
            if len(down) == 1:
                res = down[0]
        if res is None:
            for t in d.traces:
                u = p.by_id.get(t)
                if u is None:
                    continue
                if u.type == "capability":
                    serv = p.downstream(u.id, ("service",))
                    if len(serv) == 1:
                        res = serv[0]
                        break
                else:
                    r = component_for(p, u, memo, depth + 1)
                    if r is not None:
                        res = r
                        break
        if res is None and d.type == "validation":
            tgt = p.by_id.get(str(d.get("target") or ""))
            if tgt is not None:
                res = component_for(p, tgt, memo, depth + 1)
    memo[d.id] = res
    return res


def cmd_migrate(p, a):
    if a.what != "layout" or a.to != "scoped":
        raise StratumError("usage: stratum migrate layout --to scoped [--dry-run]")
    root = p.docs_root
    memo = {}
    comp_dir = {}
    for c in p.of_type("service"):
        name = str(c.get("name") or "") or slugify(c.title, 40)
        dom = str(c.get("domain") or "")
        comp_dir[c.id] = (root / "domains" / slugify(dom, 40) / "components" / name) if dom else root / "components" / name
    moves = []
    for d in p.docs:
        if component_root_of(d.path, root) is not None or d.rel.startswith(
                tuple(f"{p.cfg['project'].get('docs_root', 'docs')}/{x}/" for x in ("governance", "product", "platform",
                                                                                     "domains", "components"))):
            continue
        fname = d.path.name
        if d.type in GOVERNANCE_SUBDIR:
            dest = root / "governance" / GOVERNANCE_SUBDIR[d.type] / fname
        elif d.type == "service":
            dest = comp_dir[d.id] / fname
        elif d.type == "domain":
            dest = root / "domains" / slugify(str(d.get("name") or d.title), 40) / fname
        else:
            c = component_for(p, d, memo)
            dest = (comp_dir[c.id] / COMPONENT_SUBDIR.get(d.type, d.type) / fname) if c is not None else \
                root / "product" / PRODUCT_SUBDIR.get(d.type, d.type) / fname
        if dest.resolve() != d.path.resolve():
            moves.append((d, dest))
    for d, dest in moves:
        print(f"{'would move' if a.dry_run else 'move'}  {d.rel}  ->  {dest.relative_to(p.root).as_posix()}")
    if a.dry_run:
        print(f"\n{len(moves)} file(s) would move. IDs, traces and approvals do not change. Run without --dry-run.")
        return 0
    use_git = is_git(p.root)
    for d, dest in moves:
        dest.parent.mkdir(parents=True, exist_ok=True)
        tracked = use_git and git(p.root, "ls-files", "--error-unmatch", d.rel) is not None
        if tracked:
            subprocess.run(["git", "mv", d.rel, dest.relative_to(p.root).as_posix()], cwd=p.root, check=True,
                           capture_output=True)
        else:
            shutil.move(str(d.path), str(dest))
    for old in sorted({d.path.parent for d, _ in moves}, key=lambda x: len(x.parts), reverse=True):
        _rmdir_empty(old, root)
    cfgp = p.sdir / "config.toml"
    text = cfgp.read_text(encoding="utf-8") if cfgp.exists() else ""
    if re.search(r"^\[layout\]", text, re.M):
        text = re.sub(r'(^\[layout\][^\[]*?^mode\s*=\s*)"[^"]*"', r'\1"scoped"', text, count=1, flags=re.M | re.S)
        if 'mode = "scoped"' not in text:
            text = re.sub(r"^\[layout\]\s*$", '[layout]\nmode = "scoped"', text, count=1, flags=re.M)
    else:
        text = text.rstrip("\n") + '\n\n[layout]\nmode = "scoped"   # set by `stratum migrate layout`\n'
    cfgp.write_text(text, encoding="utf-8")
    print(f"\n{len(moves)} file(s) moved; .stratum/config.toml: [layout] mode = \"scoped\". "
          f"Check with `stratum lint` and commit the moves together.")
    return 0


# ----------------------------------------------------------------------------- lint (0.5)

def _section(body, name):
    m = re.search(rf"^##\s+{re.escape(name)}\s*$(.*?)(?=^##\s|\Z)", body, re.M | re.S)
    return m.group(1) if m else None


def _prose(body):
    """Body text without code, comments and the user's verbatim words."""
    b = re.sub(r"```.*?```", "", body, flags=re.S)
    b = re.sub(r"<!--.*?-->", "", b, flags=re.S)
    for sec in ("Request", "Discussion log", "Questions and answers", "Playback"):
        b = re.sub(rf"^##\s+{sec}\s*$.*?(?=^##\s|\Z)", "", b, flags=re.M | re.S)
    return b


def lint_v05(p, add):
    q = p.cfg.get("quality", {})
    lvl = {"warn": "warning", "error": "error"}
    horizons = q.get("horizons", ["now", "next", "later", "someday"])

    # horizons and runway
    for d in p.live("vision", "goal", "capability", "requirement"):
        if d.horizon and d.horizon not in horizons:
            add("error", "HORIZON", d.id, f"horizon '{d.horizon}' is not one of {', '.join(horizons)}")
    if q.get("runway", "warn") in lvl and p.live("adr", "architecture"):
        for c in p.live("capability"):
            if c.horizon in ("next", "later") and p.is_approved(c) and not runway_docs(p, c):
                add(lvl[q["runway"]], "RUNWAY", c.id, f"'{c.horizon}' capability is not considered by any ADR or "
                    f"architecture view: record what today's design must not block (trace it or `runway: [{c.id}]`)")
    caps = {c.id: c for c in p.live("capability")}
    order = {h: i for i, h in enumerate(horizons)}
    for c in caps.values():
        for dep in as_list(c.get("depends_on")):
            u = caps.get(dep)
            if u and c.horizon in order and u.horizon in order and order[u.horizon] > order[c.horizon]:
                add("warning", "HORIZON_DEPENDENCY", c.id, f"'{c.horizon}' depends on {dep} which is '{u.horizon}'")
    for w in p.live("work", "task"):
        if w.status in RETIRED or w.status == "done":
            continue
        hs = set()
        for t in w.traces:
            u = p.by_id.get(t)
            if u is not None and u.type in ("capability", "requirement"):
                h = cap_horizon(p, u)
                if h:
                    hs.add(h)
        late = hs - {"now"}
        if late and "now" not in hs:
            add("warning", "HORIZON_NOT_NOW", w.id, f"implements a '{'/'.join(sorted(late))}' horizon item: move it to "
                "'now' in the release plan before building it")

    # ambiguity (R1 doc lint)
    if q.get("ambiguity", "warn") in lvl:
        terms = [t.lower() for t in q.get("ambiguous_terms", [])]
        rx = re.compile(r"(?<![\w-])(" + "|".join(re.escape(t) for t in terms) + r")(?![\w-])", re.I) if terms else None
        for d in p.live("requirement", "nfr", "adr", "test-plan", "readiness", "ux-flow", "contract", "work", "task"):
            if rx is None or d.status in RETIRED or d.status == "done":
                continue
            found = sorted({m.group(1).lower() for m in rx.finditer(_prose(d.body))})
            if found:
                add(lvl[q["ambiguity"]], "AMBIGUOUS", d.id, "vague term(s): " + ", ".join(f"'{x}'" for x in found)
                    + " - replace with something measurable or testable")

    # decision briefs
    if q.get("decision_briefs", "warn") in lvl:
        for d in p.of_type("question"):
            if d.status != "open" or str(d.get("decision", "true")).lower() == "false":
                continue
            miss = [s_ for s_ in ("Options", "Recommendation") if _section(d.body, s_) is None]
            if miss:
                add(lvl[q["decision_briefs"]], "DECISION_BRIEF", d.id, f"open question without {' and '.join(miss)}: "
                    "give 2-4 options with trade-offs and your recommendation")

    # assumptions
    for asm in p.of_type("assumption"):
        if asm.status == "invalidated":
            hit = [x.id for x in p.downstream(asm.id) if x.status not in RETIRED]
            if hit:
                add("error", "ASSUMPTION_INVALIDATED", asm.id, "invalidated, but these still rely on it: "
                    + ", ".join(hit[:12]) + " - raise change requests")

    # readiness and test-first (rounds R3/R4)
    for w in p.live("work", "task"):
        if w.status not in ("in-progress", "in-review", "done"):
            continue
        if q.get("readiness", "warn") in lvl and w.tier >= int(q.get("readiness_min_tier", 2)) and w.kind != "spike":
            rdy = [r for r in p.of_type("readiness") if p.is_approved(r) and
                   (w.id in r.traces or set(r.traces) & set(w.traces))]
            if not rdy:
                add(lvl[q["readiness"]], "READINESS", w.id, f"tier {w.tier} work started without an approved readiness "
                    f"review (stratum new readiness \"...\" --traces {w.id})")
        if q.get("test_first", "warn") in lvl and (w.kind in q.get("test_first_kinds", []) or w.type == "task"):
            if not p.passing_validation(w, "test-first"):
                add(lvl[q["test_first"]], "TEST_FIRST", w.id, "no passing test-first validation: commit failing "
                    f"acceptance tests first, then `stratum validation {w.id} --kind test-first`")

    # waivers
    for wv in p.live("waiver"):
        exp = str(wv.get("expires") or "").strip()
        if not exp or exp == "[]" or exp.startswith("{{"):
            add("error", "WAIVER_EXPIRY", wv.id, "a waiver needs `expires: YYYY-MM-DD`")
        elif exp < today() and p.is_approved(wv):
            add("error", "WAIVER_EXPIRED", wv.id, f"expired on {exp}: renew it (new approval) or comply with the rule")

    # contracts: breaking changes need the consumers' owners
    for ct in p.live("contract"):
        if str(ct.get("breaking") or "").lower() != "true" or not p.is_approved(ct):
            continue
        by = {r.get("by", "").lower().lstrip("@") for r in p.approval_log
              if r.get("id") == ct.id and r.get("hash") == ct.hash() and r.get("action") == "approve"}
        for cid in as_list(ct.get("consumers")):
            c = p.by_id.get(cid)
            owner = str(c.get("owner") or "").lower().lstrip("@") if c else ""
            if owner and owner not in by and not (group_members(p, [owner]) & by):
                add("error", "CONTRACT_CONSUMER", ct.id, f"breaking change not approved by {cid}'s owner @{owner}")

    # scoped layout: documents outside their component
    if scoped(p):
        for d in p.live("requirement", "adr", "work", "task", "contract", "ux-flow", "release", "runbook", "incident"):
            if d.status in RETIRED:
                continue
            here = component_root_of(d.path, p.docs_root)
            for t in d.traces:
                u = p.by_id.get(t)
                if u is not None and u.type == "service" and "components" in u.path.parts and here is not None \
                        and not str(here).startswith(str(u.path.parent)):
                    add("warning", "COMPONENT_LOCATION", d.id,
                        f"traces component {u.id} but lives in {here.relative_to(p.root).as_posix()}")


# =====================================================================================
# Dependency manifests
# =====================================================================================

def _req_line(line):
    line = line.split("#", 1)[0].strip()
    if not line or line.startswith(("-", "git+", "http")):
        return None
    m = re.match(r"^([A-Za-z0-9][A-Za-z0-9._\-]*)(\[[^\]]*\])?\s*(.*)$", line)
    return (m.group(1).lower().replace("_", "-"), m.group(3).strip()) if m else None


def deps_package_json(text, sections=("dependencies", "devDependencies", "peerDependencies", "optionalDependencies")):
    try:
        data = json.loads(text)
    except (ValueError, TypeError):
        return {}
    out = {}
    for sec in sections:
        for k, v in (data.get(sec) or {}).items():
            out[k] = str(v)
    return out


def deps_composer(text):
    return deps_package_json(text, ("require", "require-dev"))


def deps_requirements(text):
    return dict(x for x in (_req_line(ln) for ln in text.splitlines()) if x)


def deps_pyproject(text):
    try:
        data = parse_toml(text)
    except Exception:
        return {}
    out = {}
    proj = data.get("project", {}) or {}
    for spec in proj.get("dependencies", []) or []:
        x = _req_line(spec)
        if x:
            out[x[0]] = x[1]
    for grp in (proj.get("optional-dependencies") or {}).values():
        for spec in grp:
            x = _req_line(spec)
            if x:
                out[x[0]] = x[1]
    poetry = (data.get("tool", {}) or {}).get("poetry", {}) or {}
    tables = [poetry.get("dependencies") or {}, poetry.get("dev-dependencies") or {}]
    tables += [(g or {}).get("dependencies") or {} for g in (poetry.get("group") or {}).values()]
    for t in tables:
        for k, v in t.items():
            if k.lower() != "python":
                out[k.lower()] = v if isinstance(v, str) else str((v or {}).get("version", ""))
    return out


def deps_go_mod(text):
    out, block = {}, False
    for line in text.splitlines():
        s = line.split("//", 1)[0].strip()
        if s.startswith("require ("):
            block = True
            continue
        if block and s == ")":
            block = False
            continue
        m = re.match(r"^(?:require\s+)?([^\s()]+)\s+(v\S+)$", s)
        if m and (block or s.startswith("require ")):
            out[m.group(1)] = m.group(2)
    return out


def deps_cargo(text):
    try:
        data = parse_toml(text)
    except Exception:
        return {}
    out = {}
    for sec in ("dependencies", "dev-dependencies", "build-dependencies"):
        for k, v in (data.get(sec) or {}).items():
            out[k] = v if isinstance(v, str) else str((v or {}).get("version", ""))
    return out


def deps_gemfile(text):
    return {m.group(1): m.group(2) or "" for m in
            re.finditer(r"^\s*gem\s+['\"]([^'\"]+)['\"](?:\s*,\s*['\"]([^'\"]+)['\"])?", text, re.M)}


def deps_pom(text):
    out = {}
    for m in re.finditer(r"<dependency>(.*?)</dependency>", text, re.S):
        blk = m.group(1)
        g = re.search(r"<groupId>\s*([^<]+?)\s*</groupId>", blk)
        a = re.search(r"<artifactId>\s*([^<]+?)\s*</artifactId>", blk)
        v = re.search(r"<version>\s*([^<]+?)\s*</version>", blk)
        if g and a:
            out[f"{g.group(1)}:{a.group(1)}"] = v.group(1) if v else ""
    return out


def deps_gradle(text):
    rx = (r"\b(?:implementation|api|compileOnly|runtimeOnly|testImplementation|testRuntimeOnly|kapt|"
          r"annotationProcessor)\s*\(?\s*['\"]([^:'\"]+):([^:'\"]+)(?::([^'\"]+))?['\"]")
    return {f"{m.group(1)}:{m.group(2)}": m.group(3) or "" for m in re.finditer(rx, text)}


def deps_csproj(text):
    return {m.group(1): m.group(2) or "" for m in
            re.finditer(r'<PackageReference\s+Include="([^"]+)"(?:\s+Version="([^"]*)")?', text)}


MANIFESTS = [("package.json", deps_package_json), ("composer.json", deps_composer),
             ("requirements*.txt", deps_requirements), ("pyproject.toml", deps_pyproject), ("go.mod", deps_go_mod),
             ("Cargo.toml", deps_cargo), ("Gemfile", deps_gemfile), ("pom.xml", deps_pom),
             ("build.gradle", deps_gradle), ("build.gradle.kts", deps_gradle), ("*.csproj", deps_csproj)]


def manifest_parser(path):
    name = path.rsplit("/", 1)[-1]
    for pat, fn in MANIFESTS:
        if glob_re(pat).match(name):
            return fn
    return None


def declared_packages(items):
    names = set()
    for it in items:
        for spec in as_list(it.get("packages")):
            nm = re.split(r"@(?=[^@]*$)|==|>=|<=|~=|\s", spec.strip(), maxsplit=1)[0] if not spec.startswith("@") \
                else ("@" + re.split(r"@|==|>=|<=|~=|\s", spec[1:], maxsplit=1)[0])
            names.add(nm.lower().replace("_", "-"))
    return names


# =====================================================================================
# Commands
# =====================================================================================

def get_doc(p, did):
    d = p.by_id.get(did)
    if not d:
        raise StratumError(f"unknown ID {did}")
    return d


def require_human(action):
    if os.environ.get("STRATUM_AGENT"):
        raise StratumError(f"`{action}` is human-only (STRATUM_AGENT is set in this shell).")
    if not sys.stdin.isatty():
        raise StratumError(
            f"`{action}` is a human-only action and needs an interactive terminal.\n"
            f"AI agents must never run it: ask the human to review and approve (terminal or `/stratum approve` on the PR).")


def append_log(p, rec):
    with open(p.sdir / "approvals.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def do_approve(p: Project, d: Doc, by: str, note: str = "", channel: str = "terminal", packet: str = ""):
    had_records = bool(p.approval_records.get(d.id))
    rec = {"action": "approve", "id": d.id, "type": d.type, "title": d.title, "path": d.rel,
           "hash": d.hash(), "version": str(d.get("version") or ""), "by": by, "at": now_iso(),
           "channel": channel, "note": note}
    if packet:
        rec["packet"] = packet
    append_log(p, rec)
    p.approvals[d.id] = rec
    p.approval_records[d.id].append(rec)
    names, need, _ = p.approvers_for_current(d)
    complete = len(names) >= need
    if complete and (d.status in ("draft", "proposed") or (d.status == "blocked" and not had_records)):
        write_doc(d, set_fm_field(d.text, "status", "approved"))
    return complete, len(names), need


def packet_docs(p, root):
    ids = [root.id] + as_list(root.get("packet"))
    ids += [t for t in root.traces if t in p.by_id and p.by_id[t].status in ("draft", "proposed")]
    ids += [c.id for c in p.downstream(root.id, ("task", "adr", "requirement", "nfr", "architecture", "service", "slo"))
            if c.status in ("draft", "proposed")]
    return [p.by_id[i] for i in dict.fromkeys(ids) if i in p.by_id]


def topo_order(docs):
    ids = {d.id for d in docs}
    by = {d.id: d for d in docs}
    indeg = {d.id: sum(1 for t in d.traces if t in ids) for d in docs}
    ready = sorted([i for i, n in indeg.items() if n == 0], key=lambda x: (by[x].layer if by[x].layer is not None else 9, x))
    out = []
    while ready:
        cur = ready.pop(0)
        out.append(by[cur])
        for d in docs:
            if cur in d.traces and d.id in indeg:
                indeg[d.id] -= 1
                if indeg[d.id] == 0:
                    ready.append(d.id)
    out += [d for d in docs if d not in out]
    return out


def cmd_approve(p, a):
    channel = a.channel
    if channel not in p.cfg["approval"].get("channels", ["terminal", "pr"]):
        raise StratumError(f"approval channel '{channel}' is disabled in config")
    if channel == "terminal":
        require_human("approve")
        by = a.by or git_user(p.root)
    else:
        if os.environ.get("GITHUB_ACTIONS") != "true" and os.environ.get("GITLAB_CI") != "true":
            raise StratumError("--channel pr runs only inside CI (the stratum-approve workflow)")
        if not a.by:
            raise StratumError("--by <login> is required for the PR channel")
        by = a.by.lstrip("@")
        if a.trusted_config:
            # Rules come from the trusted base branch, documents from the PR branch.
            p.cfg = load_config(p.root, a.trusted_config)
            p.docs_root = p.root / p.cfg["project"]["docs_root"]
            p.reload()
    targets = []
    for did in a.ids:
        d = get_doc(p, did)
        targets += packet_docs(p, d) if a.packet else [d]
    targets = topo_order(list({d.id: d for d in targets}.values()))
    if a.packet:
        drafts = [d.id for d in targets if d.status == "draft"]
        if drafts:
            raise StratumError("set these to 'proposed' first (the agent presents them for review): " + ", ".join(drafts))
    assume = {d.id for d in targets}
    problems = {}
    for d in targets:
        probs = doc_readiness(p, d, assume=assume)
        if a.allow_unapproved_upstream:
            probs = [x for x in probs if not x.startswith("upstream ")]
        probs += authorization_problems(p, d, by, channel)
        if by.lower().lstrip("@") in p.approvers_for_current(d)[0]:
            probs.append(f"{by} already approved this version")
        if probs:
            problems[d.id] = probs
    if problems:
        eprint("Cannot approve:")
        for did, probs in problems.items():
            for x in probs:
                eprint(f"  {did}: {x}")
        return 1
    print(f"\nApproving {len(targets)} document(s) as '{by}' via {channel}:")
    for d in targets:
        print(f"  - {d.id:12} {d.type:12} {d.status:10} {d.title}   [{d.hash()}]")
    if channel == "terminal":
        ans = input(f"\nType {a.ids[0]} to approve: ").strip()
        if ans != a.ids[0]:
            print("Not approved.")
            return 1
    packet = a.ids[0] if a.packet else ""
    partial = []
    for d in targets:
        complete, have, need = do_approve(p, d, by, a.note or "", channel, packet)
        if not complete:
            partial.append(f"{d.id} ({have}/{need} approvals)")
    regenerate(p)
    print(f"Recorded {len(targets)} approval(s). STATUS.md and the index were refreshed.")
    if partial:
        print("Still waiting for more approvers (quorum): " + ", ".join(partial))
    return 0


def cmd_reject(p, a):
    require_human("reject")
    d = get_doc(p, a.id)
    ans = input(f"Type {d.id} to reject it: ").strip()
    if ans != d.id:
        print("Nothing changed.")
        return 1
    d.path.write_text(set_fm_field(d.text, "status", "rejected"), encoding="utf-8")
    append_log(p, {"action": "reject", "id": d.id, "type": d.type, "title": d.title, "path": d.rel,
                   "by": a.by or git_user(p.root), "at": now_iso(), "channel": "terminal", "note": a.note or ""})
    regenerate(p)
    print(f"Rejected {d.id}.")
    return 0


def cmd_supersede(p, a):
    require_human("supersede")
    old, new = get_doc(p, a.old), get_doc(p, a.new)
    if not p.is_current_approved(new):
        raise StratumError(f"{new.id} must be approved before it can supersede {old.id}")
    ans = input(f"Type {old.id} to mark it superseded by {new.id}: ").strip()
    if ans != old.id:
        print("Nothing changed.")
        return 1
    text = set_fm_field(set_fm_field(old.text, "status", "superseded"), "superseded_by", new.id)
    old.path.write_text(text, encoding="utf-8")
    append_log(p, {"action": "supersede", "id": old.id, "superseded_by": new.id, "title": old.title, "type": old.type,
                   "by": a.by or git_user(p.root), "at": now_iso(), "channel": "terminal", "note": a.note or ""})
    regenerate(p)
    print(f"{old.id} is now superseded by {new.id}. Run `stratum impact {old.id}` to review what depended on it.")
    return 0


def template_for(p, type_, kind=None):
    tdir = p.sdir / "templates"
    for name in ([f"{type_}-{kind}.md"] if kind else []) + [f"{type_}.md"]:
        if (tdir / name).exists():
            return tdir / name
    raise StratumError(f"no template for type '{type_}'{' kind ' + kind if kind else ''} in .stratum/templates/")


def fill_template(text, subs):
    for k, v in subs.items():
        text = text.replace("{{" + k + "}}", v)
    return text


def branch_name(p, d):
    pat = p.cfg["work"].get("branch_pattern", "{kind}/{id}-{slug}")
    kind = d.kind if d.type == "work" else d.type
    return pat.format(kind=kind or d.type, id=d.id, slug=slugify(d.title, 40) or "work")


def cmd_new(p, a):
    t = TYPE_ALIASES.get(a.type.lower(), a.type.lower())
    if a.type.lower() == "feature" and not a.kind:
        a.kind = "feature"
    if t not in TYPES:
        raise StratumError(f"unknown type '{a.type}'. Types: {', '.join(TYPES)}")
    if t == "validation":
        raise StratumError("use `stratum validation <ID> --kind spec|code` to create validations")
    if t == "work":
        if not a.kind:
            raise StratumError(f"work items need --kind: {', '.join(p.cfg['work']['kinds'])}")
        if a.kind not in p.cfg["work"]["kinds"]:
            raise StratumError(f"unknown work kind '{a.kind}'. Known: {', '.join(p.cfg['work']['kinds'])} "
                               f"(add new kinds under [work.kinds.<name>] in config.toml)")
    did = p.next_id(t, a.ns)
    traces = as_list(a.traces)
    for x in traces + as_list(a.blocks) + as_list(a.affects):
        if x not in p.by_id:
            raise StratumError(f"unknown ID {x}")
    spec = p.cfg["work"]["kinds"].get(a.kind, {}) if t == "work" else {}
    tier = a.tier if a.tier is not None else int(spec.get("tier", 2))
    due = (_dt.date.today() + _dt.timedelta(days=int(spec.get("postmortem_days", 5)))).isoformat()
    slug = slugify(a.title)
    subs = {"id": did, "title": a.title.replace('"', "'"), "date": today(), "traces": fmt_list(traces),
            "kind": a.kind or "{{kind}}", "priority": a.priority or "{{priority: must|should|could|wont}}",
            "owner": a.owner or git_user(p.root), "blocks": fmt_list(as_list(a.blocks)),
            "affects": fmt_list(as_list(a.affects)), "tier": str(tier), "postmortem_due": due,
            "branch": p.cfg["work"].get("branch_pattern", "{kind}/{id}-{slug}").format(
                kind=a.kind or t, id=did, slug=slugify(a.title, 40) or "work"),
            "request": a.request or "{{the user's request, verbatim}}",
            "namespace": p.cfg["project"].get("namespace", ""),
            "domain": getattr(a, "domain", None) or "", "name": getattr(a, "name", None) or slugify(a.title, 40),
            "horizon": getattr(a, "horizon", None) or ""}
    if t == "service":
        subs["kind"] = a.kind or "service"
    text = fill_template(template_for(p, t, a.kind if t not in ("service",) else None).read_text(encoding="utf-8"),
                         subs)
    path = target_path(p, t, did, slug, a, traces)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        raise StratumError(f"{path} already exists")
    path.write_text(text, encoding="utf-8")
    print(f"{did} created: {path.relative_to(p.root).as_posix()}")
    if t == "work":
        print(f"suggested branch: {subs['branch']}   (tier {tier}, {spec.get('checkpoints', 1)} human checkpoint(s))")
    return 0


def cmd_validation(p, a):
    target = get_doc(p, a.target)
    if target.type not in ("task", "work"):
        raise StratumError(f"{target.id} is not a task or work item")
    vid = p.next_id("validation")
    commit = (git(p.root, "rev-parse", "--short", "HEAD") or "").strip()
    rows = "\n".join(f"| E{i} | {e} | | |" for i, e in enumerate(p.evidence_for(target), 1))
    subs = {"id": vid, "title": f"{a.kind} validation of {target.id}", "date": today(), "target": target.id,
            "target_hash": target.hash(), "validation_kind": a.kind, "validator": a.validator or "",
            "commit": commit or "uncommitted", "task_title": target.title, "evidence_rows": rows,
            "target_kind": target.kind or target.type}
    text = fill_template(template_for(p, "validation", a.kind).read_text(encoding="utf-8"), subs)
    fname = f"{vid}-{target.id.lower()}-{a.kind}.md"
    if scoped(p):
        path = target.path.parent.parent / "validations" / fname
        if target.path.parent.name not in COMPONENT_SUBDIR.values() and target.path.parent.name not in \
                PRODUCT_SUBDIR.values():
            path = target.path.parent / "validations" / fname
    else:
        path = p.docs_root / TYPES["validation"]["dir"] / fname
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    print(f"{vid} created: {path.relative_to(p.root).as_posix()}  (target {target.id} @ {target.hash()})")
    return 0


def ci_result(p, a, code, what):
    if code and getattr(a, "ci", False) and p.cfg["ci"].get("mode", "warn") == "warn":
        print(f"\n[warn mode] {what} found problems, but CI mode is 'warn' so this does not fail. "
              f"Set [ci] mode = \"enforce\" in .stratum/config.toml when the team is ready.")
        return 0
    return code


def cmd_lint(p, a):
    issues = run_lint(p, base=a.base)
    if getattr(a, "domain", None):
        dom_ids = {d.id for d in p.docs if d.domain == a.domain.lower()}
        issues = [i for i in issues if i.where in dom_ids]
    errs = sum(1 for i in issues if i.level == "error")
    if a.json:
        print(json.dumps([i.as_dict() for i in issues], indent=2))
    else:
        gh = os.environ.get("GITHUB_ACTIONS") == "true" and a.ci
        for i in issues:
            if gh:
                lvl = "error" if (i.level == "error" and p.cfg["ci"]["mode"] == "enforce") else "warning"
                print(f"::{lvl}::{i.code} {i.where}: {i.msg}")
            else:
                print(i)
        print(f"\n{len(p.docs)} documents checked: {errs} error(s), {len(issues) - errs} warning(s).")
    return ci_result(p, a, 1 if errs or (a.strict and issues) else 0, "lint")


def cmd_status(p, a):
    issues = run_lint(p)
    text = build_status(p, issues)
    path = p.root / p.cfg["project"]["status_file"]
    if a.stdout:
        print(text)
        return 0
    if a.check:
        if not p.cfg["project"].get("commit_generated", True):
            print("STATUS.md is not committed in this repository (project.commit_generated = false): check skipped.")
            return 0
        old = path.read_text(encoding="utf-8") if path.exists() else ""
        if _strip_generated_line(old) != _strip_generated_line(text):
            eprint(f"{path.name} is out of date - run `stratum status` and commit it.")
            return ci_result(p, a, 1, "status --check")
        print(f"{path.name} is up to date.")
        return 0
    path.write_text(text, encoding="utf-8")
    write_index(p)
    print(f"Wrote {path.relative_to(p.root).as_posix()} and .stratum/memory/index.md")
    return 0


def cmd_index(p, a):
    out = write_index(p)
    print(f"Wrote {out.relative_to(p.root).as_posix()} ({len(p.docs)} documents)")
    return 0


def cmd_gate(p, a):
    worst = 0
    for layer in ([a.layer] if a.layer is not None else list(range(0, 6))):
        reasons = gate_check(p, layer)
        print(f"Layer {layer} {LAYERS[layer]}: {'PASSED' if not reasons else 'OPEN'}")
        for r in reasons:
            print(f"   - {r}")
        worst = worst or (1 if reasons else 0)
    return worst


def cmd_next(p, a):
    issues = run_lint(p)
    errs = [i for i in issues if i.level == "error"]
    au = p.cfg["autonomy"]
    out = ["Stratum - what to do next", "",
           "Autonomy: " + ", ".join(f"{k}={v}" for k, v in au.items()),
           "  (ask = ask before drafting; propose = draft, then ask for approval; act = do it inside the approved scope)",
           "Language: discussion={discussion} (mirror = reply in the user's own mix of Bangla/English), "
           "documents={documents}, technical terms in English={keep_terms_in_english}".format(**p.cfg["language"]),
           ""]
    n = 1
    if errs:
        out.append(f"{n}. Fix {len(errs)} lint error(s) first (`stratum lint`):")
        out += [f"     {i}" for i in errs[:8]]
        n += 1
    pending = [d for d in p.docs if d.status == "proposed"]
    if pending:
        out.append(f"{n}. Waiting for HUMAN approval - summarise and ask; never approve yourself:")
        out += [f"     - {d.label()}  ->  human: `stratum approve {d.id}` or PR comment `/stratum approve {d.id}`"
                for d in pending[:12]]
        n += 1
    oq = [q for q in p.of_type("question") if q.status == "open"]
    if oq:
        out.append(f"{n}. Open questions - ask the user and record the answer in the question document:")
        out += [f"     - {q.label()}" + (f"  (blocks {', '.join(as_list(q.get('blocks')))})" if as_list(q.get('blocks')) else "")
                for q in oq[:12]]
        n += 1
    frozen = p.frozen_services()
    if frozen:
        out.append(f"{n}. Error budget exhausted - feature work frozen, reliability work first: "
                   + ", ".join(f"{k} ({', '.join(v)})" for k, v in frozen.items()))
        n += 1
    quorum = [d for d in p.docs if d.status == "proposed" and p.approvers_for_current(d)[0]]
    if quorum:
        out.append(f"{n}. Partially approved (waiting for quorum): "
                   + ", ".join(f"{d.id} {len(p.approvers_for_current(d)[0])}/{p.approvers_for_current(d)[1]}" for d in quorum))
        n += 1
    work = [w for w in p.of_type("work") if w.status not in RETIRED | {"done"}]
    if work:
        out.append(f"{n}. Work items in flight (skill stratum-work):")
        for w in work[:12]:
            out.append(f"     - {w.label()}  [{w.kind}, tier {w.tier}, {w.status}]  branch: {w.get('branch') or branch_name(p, w)}")
        n += 1
    execs = [d for d in p.of_type("task", "work") if p.is_executable(d)]
    need_spec = [t for t in execs if t.status == "approved" and p.needs_spec_validation(t) and not p.passing_validation(t, "spec")]
    ready = [t for t in execs if t.status == "approved" and t not in need_spec and not p.open_questions_blocking(t.id)]
    review = [t for t in execs if t.status == "in-review" and not p.passing_validation(t, "code")]
    if need_spec:
        out.append(f"{n}. Spec validation needed (validator role, fresh context): "
                   + ", ".join(f"`stratum validation {t.id} --kind spec`" for t in need_spec[:6]))
        n += 1
    if ready:
        out.append(f"{n}. Ready to implement (implementer role, skill stratum-implement): " + ", ".join(t.id for t in ready[:10]))
        n += 1
    if review:
        out.append(f"{n}. Code validation needed (validator role): " + ", ".join(t.id for t in review[:10]))
        n += 1
    for layer in range(0, 5):
        reasons = gate_check(p, layer)
        if reasons:
            out.append(f"{n}. Earliest open layer gate: {layer} {LAYERS[layer]} ({len(reasons)} item(s)). Skill: {LAYER_SKILL[layer]}")
            out += [f"     - {r}" for r in reasons[:8]]
            n += 1
            break
    if p.cfg["gates"]["mode"] == "local":
        out += ["", "Gate mode 'local': any slice may proceed once its own upstream documents are approved.",
                "New request from the user (feature, bug, refactor, upgrade, optimisation, ...)? Use skill stratum-work."]
    print("\n".join(out))
    return 0


def _print_tree(p, did, children, depth, seen):
    for c in children(did):
        d = p.by_id.get(c)
        if d:
            ok = " ✓" if p.is_approved(d) and p.approval_required(d) else ""
            print("  " * depth + f"- {c}  {d.title}  [{d.type}{'/' + d.kind if d.kind else ''}, {d.status}{ok}]")
        else:
            print("  " * depth + f"- {c}  (unknown)")
        if c not in seen:
            seen.add(c)
            _print_tree(p, c, children, depth + 1, seen)


def cmd_trace(p, a):
    d = get_doc(p, a.id)
    print(f"{d.label()}  [{d.type}, {d.status}]  {d.rel}\n\nUpstream - why it exists:")
    _print_tree(p, d.id, lambda x: p.by_id[x].traces if x in p.by_id else [], 1, {d.id})
    print("\nDownstream - what depends on it:")
    _print_tree(p, d.id, lambda x: p.down.get(x, []), 1, {d.id})
    return 0


def cmd_impact(p, a):
    d = get_doc(p, a.id)
    if getattr(a, "what_if", False):
        return what_if(p, d)
    ids = p.closure(d.id, "down")
    print(f"Changing {d.label()} affects {len(ids)} downstream document(s):\n")
    for x in ids:
        dd = p.by_id.get(x)
        if dd:
            flag = "RE-APPROVAL NEEDED" if p.is_approved(dd) and p.approval_required(dd) else "update"
            print(f"  [{flag:18}] {dd.id:12} {dd.type:12} {dd.status:12} {dd.title}")
    targets = {d.id} | set(ids)
    ext = [r for r in p.external.values() if targets & set(r.get("traces", []))]
    if ext:
        print(f"\nOther repositories ({len(ext)} document(s) trace it):")
        for r in ext:
            print(f"  [{'RE-APPROVAL NEEDED' if r.get('approved') else 'update':18}] {r['id']:14} {r.get('type', ''):12} "
                  f"{r.get('status', ''):12} {r.get('title', '')}  ({r.get('repo')})")
    if d.type == "service" and as_list(d.get("provides")):
        _, consumers = api_maps(all_services(p))
        cons = sorted({c for x in as_list(d.get("provides")) for c in consumers.get(x, []) if c != d.id})
        if cons:
            print("\nServices consuming its APIs/events: " + ", ".join(cons))
    return 0


def cmd_show(p, a):
    d = get_doc(p, a.id)
    print(f"{d.label()}\n  file: {d.rel}\n  type: {d.type}{('/' + d.kind) if d.kind else ''}   layer: {d.layer}   status: {d.status}")
    print(f"  approval: {p.approval_state(d)}   hash: {d.hash()}")
    print(f"  traces: {', '.join(d.traces) or '-'}\n  downstream: {', '.join(p.down.get(d.id, [])) or '-'}")
    for q in p.open_questions_blocking(d.id):
        print(f"  BLOCKED by open question {q.id}: {q.title}")
    if d.type in ("task", "work"):
        if d.type == "work":
            spec = p.kind_spec(d) or {}
            print(f"  kind: {d.kind}  tier: {d.tier}  checkpoints: {spec.get('checkpoints', 1)}  branch: {d.get('branch') or branch_name(p, d)}")
            print(f"  child tasks: {', '.join(c.id for c in p.children(d)) or '- (the work item is executed directly)'}")
        if p.is_executable(d):
            for kind in ("spec", "code"):
                v = p.passing_validation(d, kind)
                print(f"  {kind} validation: {'PASS ' + v.id if v else 'none for current version'}")
    return 0


def cmd_check(p, a):
    d = get_doc(p, a.id)
    probs = doc_readiness(p, d)
    if probs:
        print(f"{d.id} is NOT ready for approval:")
        for x in probs:
            print(f"  - {x}")
        return 1
    print(f"{d.id} is ready for human review. Set status: proposed and ask the user.")
    return 0


def cmd_hash(p, a):
    print(get_doc(p, a.id).hash())
    return 0


def changed_files(root, base):
    if not is_git(root):
        raise StratumError("this check needs a git repository")
    files = set()
    if base:
        out = git(root, "diff", "--name-only", f"{base}...HEAD")
        if out is None:
            raise StratumError(f"cannot diff against '{base}'")
        files |= set(out.splitlines())
    for args in (["diff", "--name-only", "HEAD"], ["diff", "--name-only", "--cached"],
                 ["ls-files", "--others", "--exclude-standard"]):
        out = git(root, *args)
        if out:
            files |= set(out.splitlines())
    return sorted(f for f in files if f.strip())


def item_from_branch(p):
    br = current_branch(p.root)
    m = re.search(r"(?:[A-Z][A-Z0-9]*-)?(?:WI|TASK)-\d{4,}", br)
    return p.by_id.get(m.group(0)) if m else None


def exec_units(p, d):
    return [d] if p.is_executable(d) else p.children(d)


def scope_violations(p, d, files):
    globs = []
    for u in exec_units(p, d) + ([d] if d not in exec_units(p, d) else []):
        globs += as_list(u.get("scope"))
    allowed = globs + list(p.cfg["implementation"]["always_allowed_paths"])
    own = {d.rel} | {u.rel for u in exec_units(p, d)}
    return globs, [f for f in files if f not in own and not any(path_match(f, g) for g in allowed)]


def cmd_scope(p, a):
    d = get_doc(p, a.id) if a.id else item_from_branch(p)
    if not d or d.type not in ("task", "work"):
        raise StratumError("give a task or work item ID (or work on a branch whose name contains it)")
    files = changed_files(p.root, a.base)
    globs, bad = scope_violations(p, d, files)
    print(f"{d.id} scope: {', '.join(globs) or '(none)'}\nChanged files: {len(files)}")
    if bad:
        print("\nOUT OF SCOPE - not allowed by this work:")
        for f in bad:
            print(f"  - {f}")
        print("\nRevert these, or stop and raise a change request / new work item. Never widen scope silently.")
        return ci_result(p, a, 1, "scope")
    print("All changes are inside the approved scope.")
    return 0


def deps_changes(p, base):
    out = []
    for f in changed_files(p.root, base):
        fn = manifest_parser(f)
        if not fn:
            continue
        old_text = (git(p.root, "show", f"{base}:{f}") if base else git(p.root, "show", f"HEAD:{f}")) or ""
        newp = p.root / f
        new_text = newp.read_text(encoding="utf-8", errors="replace") if newp.exists() else ""
        old, new = fn(old_text), fn(new_text)
        for name in sorted(set(old) | set(new)):
            if name not in old:
                out.append((f, "added", name, "", new[name]))
            elif name not in new:
                out.append((f, "removed", name, old[name], ""))
            elif old[name] != new[name]:
                out.append((f, "changed", name, old[name], new[name]))
    return out


def cmd_deps(p, a):
    base = a.base or default_base(p.root)
    item = get_doc(p, a.item) if a.item else item_from_branch(p)
    changes = deps_changes(p, base)
    if not changes:
        print(f"No dependency changes (compared with {base or 'HEAD'}).")
        return 0
    units = ([item] + p.children(item)) if item else []
    declared = declared_packages(units)
    denied = {x.lower() for x in as_list(p.cfg["dependencies"].get("denied"))}
    radar = load_radar(p)
    unlisted = str(p.cfg["radar"].get("unlisted", "warn")).lower()
    refs = (item.traces + as_list(item.get("packet"))) if item else []
    has_adr = any(p.type_of(x) == "adr" and p.approved_id(x) for x in refs)
    bad = []
    print(f"Dependency changes compared with {base or 'HEAD'}" + (f" (governed by {item.id})" if item else "") + ":\n")
    for f, what, name, old, new in changes:
        key = name.lower().replace("_", "-")
        flag = ""
        eco = ECOSYSTEM.get(getattr(manifest_parser(f), "__name__", ""), "")
        ring = (radar.get(eco, {}).get(key) or radar.get("any", {}).get(key)) if radar else None
        if key in denied and what != "removed":
            flag = "DENIED"
        elif p.cfg["dependencies"].get("require_declaration", True) and what != "removed" and key not in declared:
            flag = "UNDECLARED"
        elif what == "added" and ring == "hold":
            flag = "RADAR_HOLD"
        elif what == "added" and ring in ("assess", "trial") and not has_adr:
            flag = "NEEDS_ADR"
        elif what == "added" and radar and ring is None and unlisted == "error":
            flag = "UNLISTED"
        elif what == "added" and radar and ring is None and unlisted == "warn":
            print(f"  {'note':10} {name} is not on the tech radar ({eco}) - consider adding it")
        if flag:
            bad.append(name)
        print(f"  {flag:10} {what:8} {name}  {old or '-'} -> {new or '-'}   ({f})")
    if bad:
        print("\nEvery added or upgraded package must be listed in the approved work item's `packages:` field"
              + ("" if item else " - and no work item was found (use --item or a branch named after it)") + ".")
        return ci_result(p, a, 1, "deps check")
    print("\nAll dependency changes are declared in the approved work.")
    return 0


def section_text(d, name):
    c = section_content(parse_sections(d.body), name)
    return re.sub(r"<!--.*?-->", "", c or "", flags=re.S).strip()


def cmd_pr(p, a):
    d = get_doc(p, a.id)
    if a.what == "branch":
        print(d.get("branch") or branch_name(p, d))
        return 0
    prefix = d.kind if d.type == "work" else d.type
    title = f"[{prefix}] {d.id}: {d.title}"
    if a.what == "title":
        print(title)
        return 0
    L = [f"## {title}", ""]
    if d.get("summary"):
        L += [f"> {d.get('summary')}", ""]
    spec = p.kind_spec(d) or {}
    L.append(f"**Work:** `{d.id}` - type: {d.type} - kind: {d.kind or '-'} - tier: {d.tier} - status: {d.status} - "
             f"human checkpoints: {spec.get('checkpoints', 1)}")
    L.append("")
    req = section_text(d, "Request") or section_text(d, "Goal")
    if req:
        L += ["### Request", "", req, ""]
    L += ["### Why this change exists (traceability)", ""]
    for x in p.closure(d.id, "up"):
        u = p.by_id.get(x)
        if u:
            L.append(f"- `{u.id}` {u.title} ({u.type}, {u.status}{', approved' if p.is_approved(u) else ''})")
    if not p.closure(d.id, "up"):
        L.append("- (no upstream documents)")
    L.append("")
    docs = [d] + [x for x in packet_docs(p, d) if x is not d] + [c for c in p.children(d) if c not in packet_docs(p, d)]
    L += ["### Documents in this change", "", "| ID | Type | Status | Approval |", "|---|---|---|---|"]
    for x in dict.fromkeys(docs):
        rec = p.approvals.get(x.id)
        appr = f"{p.approval_state(x)}" + (f" by {rec.get('by')} ({rec.get('channel', 'terminal')})" if rec else "")
        L.append(f"| `{x.id}` | {x.type}{'/' + x.kind if x.kind else ''} | {x.status} | {appr} |")
    L.append("")
    names = [s for s in spec.get("sections", []) if s not in ("Acceptance criteria",)]
    ev = [(nm, section_text(d, nm)) for nm in names]
    if any(t for _, t in ev):
        L += ["### Evidence and details", ""]
        for nm, t in ev:
            if t:
                L += [f"**{nm}**", "", t, ""]
    ac = section_text(d, "Acceptance criteria")
    if ac:
        L += ["### Acceptance criteria", "", ac, ""]
    units = exec_units(p, d)
    L += ["### Validation", "", "| Item | Spec validation | Code validation |", "|---|---|---|"]
    for u in units:
        sv, cv = p.passing_validation(u, "spec"), p.passing_validation(u, "code")
        L.append(f"| `{u.id}` | {'pass ' + sv.id if sv else 'missing'} | {'pass ' + cv.id if cv else 'missing'} |")
    L += ["", "Required evidence for this kind:", ""]
    L += [f"- [ ] {e}" for e in p.evidence_for(d)]
    L.append("")
    base = a.base or default_base(p.root)
    if is_git(p.root):
        try:
            globs, bad = scope_violations(p, d, changed_files(p.root, base))
            L += ["### Scope check", "", f"Scope: `{', '.join(globs) or '-'}` compared with `{base or 'HEAD'}`: "
                  + ("all changes inside scope." if not bad else "**out of scope:** " + ", ".join(f"`{b}`" for b in bad)), ""]
            ch = deps_changes(p, base)
            if ch:
                L += ["### Dependency changes", "", "| Change | Package | From | To | File |", "|---|---|---|---|---|"]
                L += [f"| {w} | `{n}` | {o or '-'} | {nv or '-'} | {f} |" for f, w, n, o, nv in ch]
                L.append("")
        except StratumError as e:
            L += [f"_Scope/dependency check skipped: {e}_", ""]
    errs = [i for i in run_lint(p) if i.level == "error"]
    L += ["### Workflow checks", "", f"- `stratum lint`: {len(errs)} error(s)",
          "", "### Reviewer checklist", "",
          "- [ ] The change does what the request asked, and nothing more",
          "- [ ] Decisions and trade-offs are acceptable (see linked ADRs)",
          "- [ ] Evidence above is convincing",
          "- [ ] Documentation and STATUS.md are updated",
          "", f"<!-- generated by `stratum pr body {d.id}` -->"]
    text = "\n".join(L) + "\n"
    if a.out:
        Path(a.out).write_text(text, encoding="utf-8")
        print(f"Wrote {a.out}")
    else:
        print(text)
    return 0


def cmd_owner(p, a):
    for path in a.paths:
        rel = Path(path).as_posix().lstrip("./")
        svcs = p.services_for_path(rel)
        print(f"{rel}:")
        if not svcs:
            print("  not mapped to any documented service yet (brownfield gap). "
                  "Document this area first: skill stratum-onboard, 'document on touch'.")
        for s in svcs:
            print(f"  service {s.id}  {s.title}  [{s.status}{', approved' if p.is_approved(s) else ''}]  owner: {s.get('owner') or '-'}")
            for r in s.traces:
                u = p.by_id.get(r)
                if u:
                    print(f"     upstream  {u.id:10} {u.type:12} {u.title}")
            for dd in p.downstream(s.id):
                print(f"     downstream {dd.id:10} {dd.type:12} {dd.title} [{dd.status}]")
        active = [w for w in p.of_type("task", "work") if w.status in ("approved", "in-progress", "in-review")
                  and any(path_match(rel, g) for g in as_list(w.get("scope")))]
        for w in active:
            print(f"  active work {w.id}  {w.title}  [{w.status}]")
    return 0


SIGNALS = {
    "Deployment": ["**/Dockerfile*", "**/docker-compose*.y*ml", "**/Chart.yaml", "**/*.tf", "**/serverless.y*ml",
                   "**/Procfile", "**/k8s/**", "**/kubernetes/**", "**/helm/**"],
    "API contracts": ["**/*.proto", "**/openapi*.y*ml", "**/openapi*.json", "**/swagger*.y*ml", "**/swagger*.json",
                      "**/*.graphql", "**/asyncapi*.y*ml"],
    "Database / migrations": ["**/migrations/**", "**/migrate/**", "**/*.sql", "**/schema.prisma", "**/alembic/**",
                              "**/liquibase/**", "**/flyway/**"],
    "CI/CD": [".github/workflows/*", ".gitlab-ci.yml", "**/Jenkinsfile", "azure-pipelines.yml", ".circleci/*",
              "bitbucket-pipelines.yml"],
    "Tests": ["**/test/**", "**/tests/**", "**/__tests__/**", "**/spec/**", "**/*_test.*", "**/*.test.*", "**/*.spec.*"],
}


def cmd_scan(p, a):
    if is_git(p.root):
        files = [f for f in (git(p.root, "ls-files", "--cached", "--others", "--exclude-standard") or "").splitlines() if f]
    else:
        files = []
        for dirpath, dirnames, filenames in os.walk(p.root):
            dirnames[:] = [x for x in dirnames if not x.startswith(".") and x not in ("node_modules", "vendor")]
            files += [Path(dirpath, fn).relative_to(p.root).as_posix() for fn in filenames]
    src = [f for f in files if not any(path_match(f, g) for g in p.cfg["adoption"]["ignore"])]
    top = defaultdict(int)
    ext = defaultdict(int)
    for f in src:
        top[f.split("/", 1)[0] if "/" in f else "(root files)"] += 1
        ext[Path(f).suffix.lower() or "(none)"] += 1
    manifests = [f for f in files if manifest_parser(f) and "node_modules/" not in f]
    roots = sorted({f.rsplit("/", 1)[0] if "/" in f else "." for f in manifests}
                   | {f.rsplit("/", 1)[0] if "/" in f else "." for f in files if re.search(r"(^|/)Dockerfile[^/]*$", f)})
    L = ["# Repository inventory", "",
         "<!-- GENERATED by `stratum scan`. Raw facts for brownfield onboarding (skill stratum-onboard).",
         "     Agents: turn this into retroactive documents (origin: retroactive); never guess what a component does -",
         "     read the code, and ask when unclear. -->", "",
         f"_Scanned {now_iso()}: {len(files)} files, {len(src)} source files after ignores._", "",
         "## Top-level directories", "", "| Directory | Source files | Covered by a service doc |", "|---|---|---|"]
    for d_, n in sorted(top.items(), key=lambda x: -x[1])[:40]:
        cov = "yes" if p.services_for_path(d_ + "/x") else "no"
        L.append(f"| `{d_}` | {n} | {cov} |")
    L += ["", "## Languages (by extension)", "", "| Extension | Files |", "|---|---|"]
    L += [f"| `{e}` | {n} |" for e, n in sorted(ext.items(), key=lambda x: -x[1])[:20]]
    L += ["", "## Dependency manifests", "", "| Manifest | Dependencies |", "|---|---|"]
    for m in manifests[:200]:
        try:
            n = len(manifest_parser(m)((p.root / m).read_text(encoding="utf-8", errors="replace")))
        except OSError:
            n = "?"
        L.append(f"| `{m}` | {n} |")
    L += ["", "## Candidate service / deployable roots", "",
          "Directories with their own manifest or Dockerfile. Each is a candidate for a service document with `code_paths`.", ""]
    for r in roots:
        cov = [s.id for s in p.services_for_path((r + "/x") if r != "." else "x")]
        L.append(f"- `{r}`" + (f" - documented by {', '.join(cov)}" if cov else " - **not documented**"))
    for name, pats in SIGNALS.items():
        hits = [f for f in files if any(path_match(f, g) for g in pats)]
        L += ["", f"## {name} ({len(hits)})", ""]
        L += [f"- `{h}`" for h in hits[:40]] or ["_None found._"]
        if len(hits) > 40:
            L.append(f"- ... {len(hits) - 40} more")
    out = p.sdir / "memory" / "inventory.md"
    out.write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"Wrote {out.relative_to(p.root).as_posix()}: {len(src)} source files, {len(manifests)} manifests, "
          f"{len(roots)} candidate service roots.")
    return 0


def _signal_hit(text, sig):
    s = sig.lower()
    if re.search(r"[ঀ-৿]", s):
        return s in text
    return re.search(r"(?<![a-z0-9])" + re.escape(s) + r"(?![a-z0-9])", text) is not None


def route_message(p, message):
    text = message.lower()
    routes = copy.deepcopy(ROUTES)
    for intent, extra in (p.cfg.get("routing", {}).get("signals", {}) or {}).items():
        routes.setdefault(intent, {"skill": "stratum-work" if intent.startswith("work:") else intent,
                                   "signals": []})["signals"] += as_list(extra)
    ranked = []
    for intent, spec in routes.items():
        hits = [s for s in spec["signals"] if _signal_hit(text, s)]
        if hits:
            score = sum(1 + 0.5 * (len(h.split()) - 1) for h in hits)
            ranked.append((score, intent, spec, hits))
    ranked.sort(key=lambda x: -x[0])
    ids = list(dict.fromkeys(re.findall(r"\b(?:[A-Z][A-Z0-9]*-)?[A-Z]+-\d{4,}\b", message)))
    tokens = {w for w in re.findall(r"[a-z0-9ঀ-৿]{3,}", text) if w not in _STOP}
    related = []
    for d in p.docs:
        words = set(re.findall(r"[a-z0-9ঀ-৿]{3,}", f"{d.title} {d.get('summary') or ''}".lower()))
        sc = len(tokens & words) + (10 if d.id in ids else 0)
        if sc:
            related.append((sc, d))
    related.sort(key=lambda x: (-x[0], x[1].id))
    paths = [x for x in re.findall(r"(?<![\w@])[\w.\-]+(?:/[\w.\-]+)+|\b[\w\-]+\.[a-z]{1,5}\b", message)
             if "/" in x or (p.root / x).exists()]
    areas = [(x, p.services_for_path(x.lstrip("./"))) for x in dict.fromkeys(paths)]
    questions = []
    for q in p.of_type("question"):
        if q.status == "open":
            qwords = set(re.findall(r"[a-z0-9ঀ-৿]{3,}", f"{q.title} {q.get('summary') or ''}".lower()))
            if q.id in ids or len(tokens & qwords) >= 2:
                questions.append(q)
    if not ranked:
        confidence = "none"
    elif len(ranked) == 1 or ranked[0][0] - ranked[1][0] >= 1:
        confidence = "high" if ranked[0][0] >= 2 else "medium"
    else:
        confidence = "low"
    return {"ranked": ranked, "ids": ids, "related": related[:6], "areas": areas, "questions": questions,
            "confidence": confidence}


def cmd_route(p, a):
    r = route_message(p, a.message)
    if a.json:
        print(json.dumps({
            "confidence": r["confidence"],
            "intents": [{"intent": i, "skill": s["skill"], "kind": s.get("kind"), "score": sc, "signals": h}
                        for sc, i, s, h in r["ranked"][:5]],
            "mentioned_ids": r["ids"],
            "related": [{"id": d.id, "type": d.type, "title": d.title, "status": d.status} for _, d in r["related"]],
            "code_areas": [{"path": x, "services": [s.id for s in svcs]} for x, svcs in r["areas"]],
            "may_answer_questions": [q.id for q in r["questions"]]}, ensure_ascii=False, indent=2))
        return 0
    print("Likely intent (heuristic; the agent still judges the conversation as a whole):")
    if not r["ranked"]:
        print("  (no signal) - continue the current focus in .stratum/memory/working.md, or ask what the user wants.")
    for n, (sc, intent, spec, hits) in enumerate(r["ranked"][:4], 1):
        kind = f" (kind {spec['kind']})" if spec.get("kind") else ""
        print(f"  {n}. {intent:18} -> {spec['skill']}{kind}   score {sc:g}   signals: {', '.join(hits[:6])}")
    if r["ids"]:
        print("\nMentioned documents: " + ", ".join(f"{i}{'' if i in p.by_id else ' (unknown)'}" for i in r["ids"]))
    if r["related"]:
        print("\nRelated documents:")
        for _, d in r["related"]:
            print(f"  - {d.id:10} {d.type:12} {d.status:11} {d.title}")
    if r["areas"]:
        print("\nCode areas mentioned:")
        for x, svcs in r["areas"]:
            print(f"  - {x}: " + (", ".join(f"{s.id} {s.title}" for s in svcs) or "no documented service (document on touch)"))
    if r["questions"]:
        print("\nThis message may answer open questions: " + ", ".join(f"{q.id} ({q.title})" for q in r["questions"])
              + "\n  -> confirm with the user, then record the answer in the question document and set it answered.")
    guidance = {
        "high": "Proceed with the top intent's skill.",
        "medium": "Proceed with the top intent, and state your reading in one line so the user can correct it.",
        "low": "Ambiguous: ask one short question offering the top two readings before doing any work.",
        "none": "No workflow signal: answer normally, or ask what they want to achieve.",
    }[r["confidence"]]
    print(f"\nConfidence: {r['confidence']}. {guidance}")
    if r["ranked"] and r["ranked"][0][1] == "approval":
        print("Note: approval in chat is not recorded. Tell the user the exact `stratum approve ...` command "
              "or `/stratum approve ...` PR comment for the proposed IDs.")
    return 0


def cmd_sync(p, a):
    for line in sync_adapters(p, p.enabled_tools()):
        print(line)
    return 0


def cmd_init(p, a):
    report = []
    tools = parse_tools(a.tools, p.root, p.cfg, report)
    for line in report:
        print(line)
    if scoped(p):
        for sub in ("governance", "product", "platform", "domains"):
            (p.docs_root / sub).mkdir(parents=True, exist_ok=True)
    else:
        for spec in TYPES.values():
            (p.docs_root / spec["dir"]).mkdir(parents=True, exist_ok=True)
    blk = p.sdir / "adapters" / "AGENTS.block.md"
    if blk.exists():
        upsert_block(p.root / "AGENTS.md", blk.read_text(encoding="utf-8"))
        print("AGENTS.md: Stratum block installed (existing content kept)")
    save_enabled_tools(p, tools)
    print("Tools: " + ", ".join(tools))
    for line in sync_adapters(p, tools, notes=True):
        print(line)
    if not p.of_type("constitution"):
        cmd_new(p, argparse.Namespace(type="constitution", title="Project constitution", traces="", kind=None,
                                      priority=None, owner=None, blocks="", affects="", tier=None, ns=None, request=None))
        p.reload()
    if not (p.sdir / "approvals.jsonl").exists():
        (p.sdir / "approvals.jsonl").write_text("", encoding="utf-8")
    ga = p.root / ".gitattributes"
    gtext = ga.read_text(encoding="utf-8") if ga.exists() else ""
    lines = [".stratum/approvals.jsonl merge=union", "STATUS.md linguist-generated=true",
             ".stratum/memory/index.md linguist-generated=true"]
    add_lines = [ln for ln in lines if ln not in gtext]
    if add_lines:
        ga.write_text(gtext.rstrip("\n") + ("\n" if gtext else "") + "\n".join(add_lines) + "\n", encoding="utf-8")
        print(".gitattributes: union merge for the approval log (parallel PRs never conflict)")
    if not p.cfg["project"].get("commit_generated", True):
        gi = p.root / ".gitignore"
        itext = gi.read_text(encoding="utf-8") if gi.exists() else ""
        ign = [x for x in ("STATUS.md", ".stratum/memory/index.md", ".stratum/memory/index/",
                           ".stratum/memory/inventory.md", ".stratum/publish/") if x not in itext]
        if ign:
            gi.write_text(itext.rstrip("\n") + ("\n" if itext else "") + "\n".join(ign) + "\n", encoding="utf-8")
            print(".gitignore: generated views are not committed (CI publishes them)")
    if a.hooks:
        hdir = p.root / ".githooks"
        hdir.mkdir(exist_ok=True)
        shutil.copyfile(p.sdir / "adapters" / "pre-commit", hdir / "pre-commit")
        os.chmod(hdir / "pre-commit", 0o755)
        if is_git(p.root):
            git(p.root, "config", "core.hooksPath", ".githooks")
            print("git hooks: core.hooksPath -> .githooks (pre-commit runs stratum lint --ci)")
        else:
            print("git hooks: copied to .githooks/ (run `git config core.hooksPath .githooks` after `git init`)")
    if a.ci == "github":
        wf = p.root / ".github" / "workflows"
        wf.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(p.sdir / "adapters" / "github-workflow.yml", wf / "stratum.yml")
        shutil.copyfile(p.sdir / "adapters" / "github-approve.yml", wf / "stratum-approve.yml")
        print("CI: .github/workflows/stratum.yml + stratum-approve.yml (PR-comment approvals)")
    elif a.ci == "gitlab":
        print("CI: merge .stratum/adapters/gitlab-ci.yml into your .gitlab-ci.yml")
    regenerate(p)
    print("\nStratum is installed. Next: open your AI tool here and say `stratum onboard`.")
    return 0


# =====================================================================================
# Lifecycle commands for agents: propose, mark
# =====================================================================================

AGENT_MARKS = {
    "task": {"draft", "in-progress", "in-review", "done", "blocked"},
    "work": {"draft", "in-progress", "in-review", "done", "blocked"},
    "initiative": {"draft", "in-progress", "done", "blocked"},
    "question": {"open", "answered", "closed"},
    "change": {"draft", "implemented"},
    "risk": {"open", "mitigating", "closed"},
    "validation": {"pending", "final"},
}


def write_doc(d, text):
    d.path.write_text(text, encoding="utf-8")
    d.set_text(text)


def cmd_propose(p, a):
    targets = [get_doc(p, i) for i in a.ids]
    assume = {d.id for d in targets}
    bad = {}
    for d in targets:
        if d.status not in ("draft", "proposed"):
            bad[d.id] = [f"status is '{d.status}' - only draft documents can be proposed"]
            continue
        probs = [x for x in doc_readiness(p, d, assume=assume) if not x.startswith("upstream ")]
        if probs:
            bad[d.id] = probs
    if bad:
        eprint("Not ready to propose:")
        for did, probs in bad.items():
            for x in probs:
                eprint(f"  {did}: {x}")
        return 1
    for d in targets:
        text = set_fm_field(d.text, "status", "proposed")
        if not d.get("proposed_at") or a.restart:
            text = set_fm_field(text, "proposed_at", today())
        if a.author and not d.get("author"):
            text = set_fm_field(text, "author", a.author)
        write_doc(d, text)
    regenerate(p)
    print(f"Proposed: {', '.join(d.id for d in targets)}")
    for d in targets:
        rule = approval_rule(p, d)
        if rule:
            extra = []
            if rule.get("groups"):
                extra.append(f"approvers: {', '.join(rule['groups'])} (quorum {rule.get('quorum', 1)})")
            if rule.get("min_proposed_days"):
                extra.append(f"comment period: {rule['min_proposed_days']} day(s)")
            if extra:
                print(f"  {d.id}: " + "; ".join(extra))
        up = [t for t in d.traces if p.known(t) and p.type_of(t) in p.cfg["approval"]["required"]
              and not p.approved_id(t) and t not in assume]
        if up:
            print(f"  {d.id}: note - upstream {', '.join(up)} must be approved first")
    ids = " ".join(a.ids)
    print(f"\nAsk the human to review, then approve: `stratum approve {ids}` (terminal) or `/stratum approve {ids}` (PR comment).")
    return 0


def cmd_mark(p, a):
    d = get_doc(p, a.id)
    st = a.status.lower()
    allowed = AGENT_MARKS.get(d.type, {"draft"})
    if st not in allowed:
        human = st in APPROVED_LIKE | {"rejected", "accepted"} and st not in allowed
        raise StratumError(f"agents may not set '{st}' on a {d.type}" + (" - that is a human decision" if human else ""))
    probs = []
    if st == "draft" and d.status in APPROVED_LIKE:
        probs.append("an approved document cannot go back to draft - use a change request")
    if d.type in ("task", "work", "initiative"):
        exe = p.is_executable(d) and d.type != "initiative"
        approved_enough = p.is_approved(d) or not p.approval_required(d)
        if st == "in-progress":
            if not approved_enough:
                probs.append("not approved yet")
            if exe and p.needs_spec_validation(d) and not p.passing_validation(d, "spec"):
                probs.append(f"no passing spec validation for the current version (stratum validation {d.id} --kind spec)")
            for q in p.open_questions_blocking(d.id):
                probs.append(f"blocked by open question {q.id}")
        if st == "in-review" and d.status != "in-progress":
            probs.append("only in-progress work can go to review")
        if st == "done":
            if exe and not p.passing_validation(d, "code"):
                probs.append("no passing code validation for the current version")
            if d.type == "work" and not exe:
                open_c = [c.id for c in p.children(d) if c.status != "done"]
                if open_c:
                    probs.append("child tasks not done: " + ", ".join(open_c))
            if d.type == "initiative":
                open_c = [c for c in as_list(d.get("children")) if p.status_of(c) != "done"]
                if open_c:
                    probs.append("children not done: " + ", ".join(open_c))
    if d.type == "question" and st == "answered" and section_status(parse_sections(d.body), "Answer") != "ok":
        probs.append("write the answer into '## Answer' first")
    if d.type == "change" and st == "implemented":
        if not p.is_approved(d):
            probs.append("the change request is not approved")
        pending = [x for x in as_list(d.get("affects")) if p.known(x) and not p.approved_id(x)]
        if pending:
            probs.append("affected documents not re-approved yet: " + ", ".join(pending))
    if d.type == "validation" and st == "final" and str(d.get("verdict")).lower() not in ("pass", "fail"):
        probs.append("set verdict: pass or fail first")
    if probs:
        eprint(f"Cannot mark {d.id} {st}:")
        for x in probs:
            eprint(f"  - {x}")
        return 1
    text = set_fm_field(d.text, "status", st)
    if st == "in-progress" and not d.get("started_at"):
        text = set_fm_field(text, "started_at", today())
    if st == "done":
        text = set_fm_field(text, "done_at", today())
    if a.assignee:
        text = set_fm_field(text, "assignee", a.assignee)
    write_doc(d, text)
    regenerate(p)
    print(f"{d.id}: {d.status if False else st}")
    return 0


# =====================================================================================
# Scale: renumber, search
# =====================================================================================

def renumber_doc(p, d, new_id, scope_files=None, force=False):
    old = d.id
    m = ID_RE.match(new_id)
    if not m or m.group(2) != TYPES[d.type]["prefix"]:
        raise StratumError(f"{new_id} is not a valid {d.type} ID")
    if p.known(new_id):
        raise StratumError(f"{new_id} already exists")
    if p.approval_records.get(old) and not force:
        raise StratumError(f"{old} has approval records; renumbering changes its content and needs re-approval (--force)")
    rx = re.compile(r"(?<![A-Za-z0-9-])" + re.escape(old) + r"(?![0-9])")
    changed = []
    for doc in p.docs:
        if doc is not d and scope_files is not None and doc.rel not in scope_files:
            continue
        text = set_fm_field(doc.text, "id", new_id) if doc is d else doc.text
        text = rx.sub(new_id, text)
        if text != doc.text:
            doc.path.write_text(text, encoding="utf-8")
            changed.append(doc.rel)
    name = d.path.name
    new_name = (new_id + name[len(old):]) if name.startswith(old) else f"{new_id}-{name}"
    d.path.rename(d.path.with_name(new_name))
    if scope_files is None:
        fpath = p.sdir / "memory" / "foundation.md"
        if fpath.exists():
            t = fpath.read_text(encoding="utf-8")
            if rx.search(t):
                fpath.write_text(rx.sub(new_id, t), encoding="utf-8")
                changed.append(".stratum/memory/foundation.md")
    return changed


def cmd_renumber(p, a):
    if a.fix_duplicates:
        base = a.base or default_base(p.root)
        base_files = set((git(p.root, "ls-tree", "-r", "--name-only", base) or "").splitlines()) if base else set()
        scope = set(changed_files(p.root, base)) if base and is_git(p.root) else None
        groups = defaultdict(list)
        for d in p.duplicates:
            groups[d.id].append(d)
        if not groups:
            print("No duplicate IDs.")
            return 0
        for did, dups in groups.items():
            allv = [p.by_id[did]] + dups
            newer = [d for d in allv if d.rel not in base_files]
            if len(newer) == len(allv):
                newer = sorted(newer, key=lambda x: x.rel)[1:]
            for d in newer:
                p2 = Project(p.root)
                d2 = next(x for x in p2.docs if x.rel == d.rel)
                new_id = p2.next_id(d2.type, (ID_RE.match(did).group(1) or ""))
                p2.by_id.pop(did, None)
                changed = renumber_doc(p2, d2, new_id, scope_files=scope, force=a.force)
                print(f"{did} ({d.rel}) -> {new_id}; references updated in {len(changed)} file(s)")
        regenerate(Project(p.root))
        return 0
    if not (a.old and a.new):
        raise StratumError("usage: stratum renumber OLD NEW   or   stratum renumber --fix-duplicates")
    d = get_doc(p, a.old)
    changed = renumber_doc(p, d, a.new, force=a.force)
    regenerate(Project(p.root))
    print(f"{a.old} -> {a.new}; references updated in {len(changed)} file(s)")
    return 0


_TOK = re.compile(r"[a-z0-9ঀ-৿]{2,}")


def _tokens(text):
    return [t for t in _TOK.findall(str(text).lower()) if t not in _STOP]


def search_docs(p, query, types=None, domain=None, limit=10):
    import math
    from collections import Counter
    q = _tokens(query)
    if not q:
        return []
    corpus = []
    for d in p.docs:
        if (types and d.type not in types) or (domain and d.domain != domain.lower()):
            continue
        toks = _tokens(d.title) * 3 + _tokens(d.get("summary") or "") * 2 + _tokens(strip_comments(d.body))
        corpus.append((d, toks))
    for did, rec in p.external.items():
        if (types and rec.get("type") not in types) or (domain and str(rec.get("domain", "")).lower() != domain.lower()):
            continue
        corpus.append((rec, _tokens(rec.get("title", "")) * 3 + _tokens(rec.get("summary", "")) * 2))
    if not corpus:
        return []
    n = len(corpus)
    avgdl = sum(len(t) for _, t in corpus) / n or 1
    df = Counter()
    for _, toks in corpus:
        df.update(set(toks))
    k1, b = 1.5, 0.75
    out = []
    for d, toks in corpus:
        tf = Counter(toks)
        dl = len(toks) or 1
        score = 0.0
        for t in q:
            if t in tf:
                idf = math.log(1 + (n - df[t] + 0.5) / (df[t] + 0.5))
                score += idf * tf[t] * (k1 + 1) / (tf[t] + k1 * (1 - b + b * dl / avgdl))
        did = d.id if isinstance(d, Doc) else d.get("id", "")
        if did and did.lower() in query.lower():
            score += 10
        if score > 0.01:
            out.append((score, d))
    out.sort(key=lambda x: -x[0])
    return out[:limit]


def cmd_search(p, a):
    res = search_docs(p, a.query, [TYPE_ALIASES.get(a.type, a.type)] if a.type else None, a.domain, a.limit)
    if a.json:
        print(json.dumps([{"score": round(s, 3), "id": d.id if isinstance(d, Doc) else d.get("id"),
                           "type": d.type if isinstance(d, Doc) else d.get("type"),
                           "title": d.title if isinstance(d, Doc) else d.get("title"),
                           "status": d.status if isinstance(d, Doc) else d.get("status"),
                           "path": d.rel if isinstance(d, Doc) else f"{d.get('repo')}:{d.get('path')}"}
                          for s, d in res], ensure_ascii=False, indent=2))
        return 0
    if not res:
        print("No matches.")
        return 0
    for s, d in res:
        if isinstance(d, Doc):
            print(f"{s:6.2f}  {d.id:14} {d.type:12} {d.status:11} {d.title}   ({d.rel})")
        else:
            print(f"{s:6.2f}  {d.get('id', ''):14} {d.get('type', ''):12} {d.get('status', ''):11} {d.get('title', '')}"
                  f"   ({d.get('repo')}:{d.get('path')}, external)")
    return 0


# =====================================================================================
# Federation: publish, registry, graph, catalog, contracts
# =====================================================================================

def export_catalog(p):
    ns = p.namespace()
    repo = p.cfg["federation"].get("repo") or p.root.name
    frozen = p.frozen_services()
    docs = []
    for d in p.docs:
        if d.type == "validation":
            continue
        docs.append({"id": d.id, "type": d.type, "kind": d.kind, "title": d.title, "status": d.status,
                     "approved": p.is_current_approved(d), "domain": d.domain, "level": d.level, "traces": d.traces,
                     "summary": str(d.get("summary") or ""), "path": d.rel, "owner": str(d.get("owner") or ""),
                     "children": as_list(d.get("children")), "pr": str(d.get("pr") or ""),
                     "namespace": ns, "repo": repo})
    services = []
    for s in p.live("service"):
        services.append({"id": s.id, "title": s.title, "owner": str(s.get("owner") or ""), "domain": s.domain,
                         "criticality": str(s.get("criticality") or ""), "status": s.status,
                         "approved": p.is_current_approved(s), "code_paths": as_list(s.get("code_paths")),
                         "provides": as_list(s.get("provides")), "consumes": as_list(s.get("consumes")),
                         "contracts": as_list(s.get("contracts")),
                         "slos": [x.id for x in p.downstream(s.id, ("slo",))], "frozen": s.id in frozen,
                         "summary": str(s.get("summary") or ""), "namespace": ns, "repo": repo})
    return {"schema": "stratum.catalog/1", "namespace": ns, "repo": repo, "generated_at": now_iso(),
            "stratum_version": VERSION, "documents": docs, "services": services}


def cmd_publish(p, a):
    data = export_catalog(p)
    out = Path(a.out) if a.out else p.sdir / "publish" / "catalog.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Wrote {out} ({len(data['documents'])} documents, {len(data['services'])} services)")
    if a.to_registry:
        reg = p.cfg["federation"].get("registry_path")
        if not reg:
            raise StratumError("--to-registry needs [federation] registry_path")
        name = (data["namespace"] or data["repo"]).replace("/", "_")
        dst = (p.root / reg / "catalog" / f"{name}.json").resolve()
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(out, dst)
        print(f"Copied to {dst} - commit it in the registry repository (CI usually does this).")
    return 0


def all_services(p):
    local = export_catalog(p)["services"] if p.of_type("service") else []
    ids = {s["id"] for s in local}
    return local + [s for s in p.external_services if s.get("id") not in ids]


def api_maps(services):
    providers, consumers = defaultdict(list), defaultdict(list)
    for s in services:
        for x in s.get("provides", []):
            providers[x].append(s["id"])
        for x in s.get("consumes", []):
            consumers[x].append(s["id"])
    return providers, consumers


def cmd_registry(p, a):
    if a.what == "init":
        (p.root / "catalog").mkdir(exist_ok=True)
        (p.root / "config").mkdir(exist_ok=True)
        for src, dst in (("org.toml", p.root / "config" / "org.toml"), ("tech-radar.toml", p.root / "tech-radar.toml")):
            tpl = p.sdir / "templates" / src
            if not dst.exists() and tpl.exists():
                shutil.copyfile(tpl, dst)
                print(f"created {dst.relative_to(p.root).as_posix()}")
        print("Registry ready. Service repositories set [federation] registry_path and `extends = [\"registry:config/org.toml\"]`,\n"
              "publish with `stratum publish --to-registry` (or from CI), then run `stratum registry build` here.")
        return 0
    sources = [export_catalog(p)]
    for f in sorted((p.root / "catalog").glob("*.json")):
        try:
            sources.append(json.loads(f.read_text(encoding="utf-8")))
        except ValueError:
            raise StratumError(f"{f} is not valid JSON")
    docs, services, problems, seen = [], [], [], {}
    for src in sources:
        for d in src.get("documents", []):
            d.setdefault("namespace", src.get("namespace"))
            d.setdefault("repo", src.get("repo"))
            if d["id"] in seen and seen[d["id"]] != src.get("repo"):
                problems.append(f"duplicate ID {d['id']} in {seen[d['id']]} and {src.get('repo')}")
                continue
            seen[d["id"]] = src.get("repo")
            docs.append(d)
        for s in src.get("services", []):
            s.setdefault("namespace", src.get("namespace"))
            s.setdefault("repo", src.get("repo"))
            services.append(s)
    ids = {d["id"] for d in docs}
    for d in docs:
        for t in d.get("traces", []):
            if t not in ids:
                problems.append(f"{d['id']} ({d['repo']}) traces unknown {t}")
    providers, consumers = api_maps(services)
    for x, cons in consumers.items():
        if x not in providers:
            problems.append(f"{x} is consumed by {', '.join(cons)} but no service provides it")
    status = {d["id"]: d.get("status") for d in docs}
    initiatives = []
    for d in docs:
        if d.get("type") == "initiative":
            ch = d.get("children", [])
            done = sum(1 for c in ch if status.get(c) == "done")
            initiatives.append({"id": d["id"], "title": d["title"], "status": d["status"], "children": ch,
                                "done": done, "total": len(ch),
                                "missing": [c for c in ch if c not in status]})
    reg = {"schema": "stratum.registry/1", "generated_at": now_iso(), "sources": [s.get("repo") for s in sources],
           "documents": docs, "services": services,
           "apis": {x: {"providers": providers.get(x, []), "consumers": consumers.get(x, [])}
                    for x in sorted(set(providers) | set(consumers))},
           "initiatives": initiatives, "problems": problems}
    (p.root / "registry.json").write_text(json.dumps(reg, ensure_ascii=False, indent=2), encoding="utf-8")
    by_domain = defaultdict(list)
    for s in services:
        by_domain[s.get("domain") or "(no domain)"].append(s)
    L = ["# Service catalog", "", f"<!-- GENERATED by `stratum registry build` {now_iso()} -->", "",
         f"{len(services)} services from {len(sources)} source(s). Problems: {len(problems)}.", ""]
    for dom in sorted(by_domain):
        L += [f"## {dom}", "", "| Service | Title | Repo | Owner | Criticality | Approved | SLOs | Frozen |",
              "|---|---|---|---|---|---|---|---|"]
        for s in sorted(by_domain[dom], key=lambda x: x["id"]):
            L.append(f"| `{s['id']}` | {s['title']} | {s.get('repo')} | {s.get('owner')} | {s.get('criticality')} | "
                     f"{'yes' if s.get('approved') else 'no'} | {len(s.get('slos', []))} | {'yes' if s.get('frozen') else ''} |")
        L.append("")
    (p.root / "CATALOG.md").write_text("\n".join(L), encoding="utf-8")
    L = ["# APIs and events", "", "<!-- GENERATED by `stratum registry build` -->", "",
         "| API / event | Providers | Consumers |", "|---|---|---|"]
    for x, v in reg["apis"].items():
        L.append(f"| `{x}` | {', '.join(v['providers']) or '**none**'} | {', '.join(v['consumers']) or '-'} |")
    L += ["", "## Initiatives", "", "| ID | Title | Status | Progress | Missing children |", "|---|---|---|---|---|"]
    L += [f"| `{i['id']}` | {i['title']} | {i['status']} | {i['done']}/{i['total']} | {', '.join(i['missing']) or '-'} |"
          for i in initiatives] or ["| - | - | - | - | - |"]
    L += ["", "## Problems", ""] + ([f"- {x}" for x in problems] or ["_None._"]) + [""]
    (p.root / "DEPENDENCIES.md").write_text("\n".join(L), encoding="utf-8")
    print(f"registry.json: {len(docs)} documents, {len(services)} services, {len(reg['apis'])} APIs/events, "
          f"{len(initiatives)} initiatives, {len(problems)} problem(s). Wrote CATALOG.md and DEPENDENCIES.md.")
    for x in problems[:20]:
        print(f"  - {x}")
    return 1 if (problems and a.strict) else 0


def cmd_graph(p, a):
    svcs = {s["id"]: s for s in all_services(p)}
    providers, consumers = api_maps(svcs.values())
    t = a.target
    if a.format == "mermaid" or not t:
        nodes = [s for s in svcs.values() if not a.domain or (s.get("domain") or "") == a.domain]
        keep = {s["id"] for s in nodes}
        L = ["flowchart LR"]
        for s in nodes:
            L.append(f'  {s["id"].replace("-", "_")}["{s["id"]}<br/>{s["title"]}"]')
        for x, cons in consumers.items():
            for c in cons:
                for pr in providers.get(x, []):
                    if c in keep or pr in keep:
                        L.append(f'  {c.replace("-", "_")} -- "{x}" --> {pr.replace("-", "_")}')
        print("\n".join(L))
        return 0
    if t in svcs:
        s = svcs[t]
        print(f"{t}  {s['title']}  [{s.get('repo')}]")
        print("Provides:")
        for x in s.get("provides", []):
            print(f"  {x}  <- consumed by: {', '.join(consumers.get(x, [])) or 'nobody'}")
        print("Consumes:")
        for x in s.get("consumes", []):
            print(f"  {x}  -> provided by: {', '.join(providers.get(x, [])) or 'NOBODY (broken dependency)'}")
        return 0
    print(f"{t}\n  providers: {', '.join(providers.get(t, [])) or '-'}\n  consumers: {', '.join(consumers.get(t, [])) or '-'}")
    return 0


def _yaml_str(v):
    return json.dumps(str(v), ensure_ascii=False)


def _entity_name(x):
    return re.sub(r"[^a-z0-9-]+", "-", str(x).lower()).strip("-")[:63] or "unnamed"


def cmd_catalog(p, a):
    data = export_catalog(p)
    if a.format == "json":
        text = json.dumps(data, ensure_ascii=False, indent=2)
    else:
        docs = []
        apis = {}
        for s in data["services"]:
            docs.append("\n".join([
                "apiVersion: backstage.io/v1alpha1", "kind: Component", "metadata:",
                f"  name: {_yaml_str(_entity_name(s['id'] + '-' + s['title']))}", f"  title: {_yaml_str(s['title'])}",
                f"  description: {_yaml_str(s['summary'])}", "  annotations:",
                f"    stratum.dev/id: {_yaml_str(s['id'])}", f"    stratum.dev/status: {_yaml_str(s['status'])}",
                "  tags: [\"stratum\"]", "spec:", "  type: service",
                f"  lifecycle: {'production' if s['approved'] else 'experimental'}",
                f"  owner: {_yaml_str(s['owner'] or 'unknown')}",
                f"  system: {_yaml_str(_entity_name(s['domain'] or data['namespace'] or data['repo']))}",
                "  providesApis: [" + ", ".join(_yaml_str(_entity_name(x)) for x in s["provides"]) + "]",
                "  consumesApis: [" + ", ".join(_yaml_str(_entity_name(x)) for x in s["consumes"]) + "]"]))
            for x in s["provides"]:
                apis[x] = s
        for x, s in apis.items():
            docs.append("\n".join([
                "apiVersion: backstage.io/v1alpha1", "kind: API", "metadata:", f"  name: {_yaml_str(_entity_name(x))}",
                f"  title: {_yaml_str(x)}", "spec:", f"  type: {'asyncapi' if x.startswith('event:') else 'openapi'}",
                f"  lifecycle: {'production' if s['approved'] else 'experimental'}",
                f"  owner: {_yaml_str(s['owner'] or 'unknown')}",
                f"  definition: {_yaml_str('See ' + ', '.join(s['contracts']) if s['contracts'] else 'Contract file not declared in ' + s['id'])}"]))
        text = "---\n" + "\n---\n".join(docs) + "\n"
    if a.out:
        Path(a.out).write_text(text, encoding="utf-8")
        print(f"Wrote {a.out}")
    else:
        print(text)
    return 0


def _contract_type(path):
    name = path.rsplit("/", 1)[-1].lower()
    if name.endswith(".proto"):
        return "proto"
    if name.endswith(".graphql"):
        return "graphql"
    if "asyncapi" in name:
        return "asyncapi"
    return "openapi"


def openapi_breaking(old, new):
    out = []
    methods = ("get", "put", "post", "delete", "patch", "head", "options", "trace")
    op, np_ = old.get("paths", {}) or {}, new.get("paths", {}) or {}

    def body_required(o):
        try:
            return set(o["requestBody"]["content"]["application/json"]["schema"].get("required", []))
        except (KeyError, TypeError, AttributeError):
            return set()
    for path, item in op.items():
        if path not in np_:
            out.append(f"removed path {path}")
            continue
        for m in methods:
            if m not in (item or {}):
                continue
            if m not in np_[path]:
                out.append(f"removed operation {m.upper()} {path}")
                continue
            o, n = item[m] or {}, np_[path][m] or {}
            old_req = {(x.get("name"), x.get("in")) for x in o.get("parameters", []) or [] if isinstance(x, dict) and x.get("required")}
            for x in n.get("parameters", []) or []:
                if isinstance(x, dict) and x.get("required") and (x.get("name"), x.get("in")) not in old_req:
                    out.append(f"new required parameter '{x.get('name')}' on {m.upper()} {path}")
            for code in (o.get("responses") or {}):
                if str(code).startswith("2") and code not in (n.get("responses") or {}):
                    out.append(f"removed response {code} on {m.upper()} {path}")
            added = body_required(n) - body_required(o)
            if added:
                out.append(f"new required request fields {sorted(added)} on {m.upper()} {path}")
    return out


def cmd_contracts(p, a):
    import tempfile
    base = a.base or default_base(p.root)
    files = changed_files(p.root, base)
    svc_contracts = {}
    for s in p.live("service"):
        for c in as_list(s.get("contracts")):
            svc_contracts[c.lstrip("./")] = s
    pats = p.cfg["contracts"].get("patterns", [])
    cfiles = [f for f in files if f in svc_contracts or any(path_match(f, g) for g in pats)]
    if not cfiles:
        print(f"No contract changes (compared with {base or 'HEAD'}).")
        return 0
    checkers = p.cfg["contracts"].get("checkers", {}) or {}
    results = []
    for f in cfiles:
        old = git(p.root, "show", f"{base}:{f}") if base else None
        newp = p.root / f
        new = newp.read_text(encoding="utf-8", errors="replace") if newp.exists() else None
        ctype = _contract_type(f)
        if old is None:
            results.append((f, "added", []))
            continue
        if new is None:
            results.append((f, "breaking", ["contract file deleted"]))
            continue
        cmd = checkers.get(ctype)
        if cmd:
            with tempfile.TemporaryDirectory() as td:
                bp = Path(td) / ("base-" + f.rsplit("/", 1)[-1])
                bp.write_text(old, encoding="utf-8")
                r = subprocess.run(cmd.format(base=str(bp), head=str(newp), file=f, base_ref=base or "HEAD"),
                                   shell=True, cwd=str(p.root), capture_output=True, text=True)
                results.append((f, "breaking" if r.returncode else "compatible",
                                (r.stdout + r.stderr).strip().splitlines()[-15:] if r.returncode else []))
            continue
        try:
            o, n = json.loads(old), json.loads(new)
        except ValueError:
            o = n = None
        if ctype == "openapi" and isinstance(o, dict) and isinstance(n, dict):
            br = openapi_breaking(o, n)
            results.append((f, "breaking" if br else "compatible", br))
        else:
            results.append((f, "unchecked", [f"no checker for '{ctype}' - set [contracts.checkers] {ctype} = \"<command with {{base}} {{head}}>\""]))
    providers, consumers = api_maps(all_services(p))
    print(f"Contract changes compared with {base or 'HEAD'}:\n")
    for f, res, notes in results:
        print(f"  {res.upper():10} {f}")
        for x in notes:
            print(f"             - {x}")
        owner = svc_contracts.get(f) or (p.services_for_path(f) or [None])[0]
        if owner and res == "breaking":
            affected = sorted({c for x in as_list(owner.get("provides")) for c in consumers.get(x, [])})
            print(f"             consumers to coordinate with: {', '.join(affected) or 'none known'}")
    breaking = [r for r in results if r[1] == "breaking"]
    if breaking and p.cfg["contracts"].get("require_cr_for_breaking", True):
        item = get_doc(p, a.item) if a.item else item_from_branch(p)
        refs = (item.traces + as_list(item.get("packet"))) if item else []
        ok = bool(item) and item.get("breaking_change") is True and \
            any(p.type_of(x) == "change" and p.approved_id(x) for x in refs)
        if not ok:
            print("\nBreaking contract change: the governing work item needs `breaking_change: true` and an approved"
                  " change request (CR) in its traces or packet, agreed with the consumers above.")
            return ci_result(p, a, 1, "contracts check")
    if [r for r in results if r[1] == "unchecked"]:
        print("\nSome contracts could not be checked - configure a checker (e.g. oasdiff, buf, asyncapi diff).")
    return 0


# =====================================================================================
# Governance: tech radar, fitness functions
# =====================================================================================

ECOSYSTEM = {"deps_package_json": "npm", "deps_composer": "packagist", "deps_requirements": "pypi",
             "deps_pyproject": "pypi", "deps_go_mod": "go", "deps_cargo": "cargo", "deps_gemfile": "rubygems",
             "deps_pom": "maven", "deps_gradle": "maven", "deps_csproj": "nuget"}


def load_radar(p):
    try:
        path = resolve_ref(p.root, p.cfg["radar"].get("file", ""), p.cfg)
    except StratumError:
        return {}
    if not path or not path.exists():
        return {}
    data = parse_toml(path.read_text(encoding="utf-8"))
    return {eco: {str(k).lower(): str(v).lower() for k, v in (tbl or {}).items()} for eco, tbl in data.items()
            if isinstance(tbl, dict)}


def cmd_fitness(p, a):
    import time
    checks = [c for c in p.cfg["fitness"].get("checks", []) if isinstance(c, dict)]
    if a.adr:
        checks = [c for c in checks if str(c.get("adr")) == a.adr]
    if a.id:
        checks = [c for c in checks if str(c.get("id")) == a.id]
    if not checks:
        print("No fitness checks configured ([fitness] checks = [{id = \"...\", adr = \"ADR-x\", run = \"...\"}]).")
        return 0
    results = []
    for c in checks:
        t0 = time.time()
        try:
            r = subprocess.run(str(c["run"]), shell=True, cwd=str(p.root), capture_output=True, text=True,
                               timeout=int(c.get("timeout", p.cfg["fitness"].get("timeout_seconds", 600))))
            ok, out = r.returncode == 0, (r.stdout + r.stderr).strip().splitlines()[-20:]
        except subprocess.TimeoutExpired:
            ok, out = False, ["timed out"]
        results.append({"id": c.get("id"), "adr": c.get("adr"), "ok": ok, "seconds": round(time.time() - t0, 2),
                        "output": out})
    path = p.sdir / "ops" / "fitness-results.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"at": now_iso(), "commit": (git(p.root, "rev-parse", "--short", "HEAD") or "").strip(),
                                "results": results}, indent=2), encoding="utf-8")
    for r in results:
        print(f"  {'PASS' if r['ok'] else 'FAIL'}  {r['id']:28} {r['adr'] or '-':12} {r['seconds']}s")
        if not r["ok"]:
            for line in r["output"]:
                print(f"        {line}")
    failed = [r for r in results if not r["ok"]]
    return ci_result(p, a, 1 if failed else 0, "fitness")


# =====================================================================================
# Operations: SLO actuals, initiatives, audit, metrics
# =====================================================================================

def cmd_slo(p, a):
    data = json.loads(Path(a.file).read_text(encoding="utf-8"))
    if isinstance(data, dict):
        data = data.get("slos", [])
    merged = dict(p.slo_actuals)
    unknown = []
    for r in data:
        sid = r.get("slo")
        if not sid:
            continue
        if sid not in p.by_id:
            unknown.append(sid)
        r.setdefault("as_of", now_iso())
        merged[sid] = r
    path = p.root / p.cfg["ops"]["slo_actuals"]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps([merged[k] for k in sorted(merged)], indent=2), encoding="utf-8")
    p._load_ops()
    frozen = p.frozen_services()
    print(f"Imported {len(data)} SLO actual(s) into {path.relative_to(p.root).as_posix()}.")
    if unknown:
        print("  unknown SLO IDs (ignored by checks): " + ", ".join(unknown))
    if frozen:
        print("  error budget exhausted - feature work frozen for: " + ", ".join(f"{s} ({', '.join(v)})" for s, v in frozen.items()))
    regenerate(p)
    return 0


def cmd_initiative(p, a):
    d = p.by_id.get(a.id)
    rec = None if d else p.external.get(a.id)
    if not d and not rec:
        raise StratumError(f"unknown initiative {a.id}")
    children = as_list(d.get("children")) if d else rec.get("children", [])
    title = d.title if d else rec.get("title")
    print(f"{a.id}  {title}")
    done = 0
    for c in children:
        st = p.status_of(c) if p.known(c) else "(not found)"
        done += st == "done"
        print(f"  {c:16} {st:12} {p.title_of(c) if p.known(c) else ''}")
    print(f"Progress: {pct(done, len(children))}")
    return 0


def cmd_audit(p, a):
    since = a.since or "0000-00-00"
    rows = []
    for r in p.approval_log:
        if "_bad_line" in r or str(r.get("at", ""))[:10] < since:
            continue
        d = p.by_id.get(r.get("id"))
        row = dict(r)
        row["still_valid"] = bool(d) and r.get("action", "approve") == "approve" and r.get("hash") == d.hash()
        row["current_status"] = d.status if d else "(missing)"
        if d and d.type in ("task", "work"):
            row["validations"] = [{"id": v.id, "kind": v.get("kind"), "verdict": v.get("verdict"),
                                   "validator": v.get("validator"), "commit": v.get("commit")}
                                  for k in ("spec", "code") for v in p.validations(d, k)]
            row["pr"] = str(d.get("pr") or "")
        rows.append(row)
    if a.format == "json":
        text = json.dumps({"generated_at": now_iso(), "since": since, "repo": p.root.name, "records": rows},
                          ensure_ascii=False, indent=2)
    else:
        L = [f"# Audit evidence - {p.cfg['project']['name']}", "",
             f"Generated {now_iso()} from `.stratum/approvals.jsonl` (append-only, verified in CI). Since: {since}.", "",
             "| When (UTC) | Action | ID | Title | By | Channel | Content hash | Still valid | Status now |",
             "|---|---|---|---|---|---|---|---|---|"]
        for r in rows:
            L.append(f"| {r.get('at')} | {r.get('action', 'approve')} | `{r.get('id')}` | {r.get('title', '')} | {r.get('by')} | "
                     f"{r.get('channel', 'terminal')} | `{r.get('hash', '-')}` | {'yes' if r['still_valid'] else 'no'} | {r['current_status']} |")
        ev = [r for r in rows if r.get("validations")]
        if ev:
            L += ["", "## Validation evidence for delivered work", ""]
            for r in ev:
                L.append(f"- `{r['id']}` {r.get('title', '')}" + (f" - PR {r['pr']}" if r.get("pr") else ""))
                for v in r["validations"]:
                    L.append(f"  - {v['id']}: {v['kind']} validation, verdict **{v['verdict']}**, by {v['validator']}, commit {v['commit']}")
        text = "\n".join(L) + "\n"
    if a.out:
        Path(a.out).write_text(text, encoding="utf-8")
        print(f"Wrote {a.out} ({len(rows)} record(s))")
    else:
        print(text)
    return 0


def _days(a_, b_):
    try:
        return (_dt.date.fromisoformat(str(b_)[:10]) - _dt.date.fromisoformat(str(a_)[:10])).days
    except ValueError:
        return None


def _quantiles(xs):
    xs = sorted(x for x in xs if x is not None)
    if not xs:
        return None, None
    return xs[len(xs) // 2], xs[min(len(xs) - 1, int(round(0.9 * (len(xs) - 1))))]


def compute_metrics(p):
    lead, cycle = [], []
    for d in p.docs:
        recs = p.approval_records.get(d.id)
        if recs and d.get("proposed_at"):
            lead.append(_days(d.get("proposed_at"), min(r.get("at", "") for r in recs)))
        if d.type in ("task", "work") and recs and d.get("done_at"):
            cycle.append(_days(min(r.get("at", "") for r in recs), d.get("done_at")))
    execs = [d for d in p.of_type("task", "work") if p.is_executable(d)]
    code_v = [d for d in execs if p.validations(d, "code")]
    spec_v = [d for d in execs if p.validations(d, "spec")]
    first_code = sum(1 for d in code_v if str(p.validations(d, "code")[0].get("verdict")).lower() == "pass")
    first_spec = sum(1 for d in spec_v if str(p.validations(d, "spec")[0].get("verdict")).lower() == "pass")
    rework = sum(1 for d in code_v if len(p.validations(d, "code")) > 1)
    work = p.of_type("work")
    done = [w for w in work if w.status == "done"]
    escaped = [w for w in work if w.kind in ("bugfix", "hotfix") and as_list(w.get("caused_by"))]
    by_kind = defaultdict(int)
    for w in done:
        by_kind[w.kind] += 1
    lm, lp = _quantiles(lead)
    cm, cp = _quantiles(cycle)
    return {"approval_lead_days_median": lm, "approval_lead_days_p90": lp,
            "work_cycle_days_median": cm, "work_cycle_days_p90": cp,
            "spec_first_pass": [first_spec, len(spec_v)], "code_first_pass": [first_code, len(code_v)],
            "rework_items": [rework, len(code_v)], "escaped_defects": [len(escaped), len(done)],
            "done_by_kind": dict(by_kind)}


def cmd_metrics(p, a):
    m = compute_metrics(p)
    if a.json:
        print(json.dumps(m, indent=2))
        return 0
    print("Delivery and agent-quality metrics\n")
    print(f"  approval lead time (proposed -> approved): median {m['approval_lead_days_median']} d, p90 {m['approval_lead_days_p90']} d")
    print(f"  work cycle time (approved -> done):        median {m['work_cycle_days_median']} d, p90 {m['work_cycle_days_p90']} d")
    print(f"  spec validation first-pass rate:           {pct(*m['spec_first_pass'])}")
    print(f"  code validation first-pass rate:           {pct(*m['code_first_pass'])}")
    print(f"  rework (more than one code validation):    {pct(*m['rework_items'])}")
    print(f"  escaped defects (bugfix/hotfix with caused_by per done work item): {pct(*m['escaped_defects'])}")
    print("  done by kind: " + (", ".join(f"{k} {v}" for k, v in sorted(m["done_by_kind"].items())) or "-"))
    return 0


# =====================================================================================
# MCP server (optional): the same agent-safe commands over the Model Context Protocol (stdio)
# =====================================================================================

MCP_TOOLS = {
    "stratum_next": ("What to do next: autonomy/language settings, pending approvals, open questions, work in flight, earliest open gate.",
                     {}, lambda x: ["next"]),
    "stratum_route": ("Infer what a user message is about: intent, skill, related documents, code areas, open questions it may answer.",
                      {"message": "string"}, lambda x: ["route", x["message"]]),
    "stratum_search": ("Full-text search over documents (BM25), including registry documents.",
                       {"query": "string", "type": "string?", "domain": "string?"},
                       lambda x: ["search", x["query"]] + (["--type", x["type"]] if x.get("type") else [])
                       + (["--domain", x["domain"]] if x.get("domain") else [])),
    "stratum_show": ("State of one document: status, approval, traces, validations.", {"id": "string"}, lambda x: ["show", x["id"]]),
    "stratum_trace": ("Why a document exists (upstream) and what depends on it (downstream).", {"id": "string"},
                      lambda x: ["trace", x["id"]]),
    "stratum_impact": ("Everything affected by changing a document, including other repositories.", {"id": "string"},
                       lambda x: ["impact", x["id"]]),
    "stratum_owner": ("Which service and decisions govern a file path.", {"path": "string"}, lambda x: ["owner", x["path"]]),
    "stratum_check": ("Is a document ready for approval? Lists every problem.", {"id": "string"}, lambda x: ["check", x["id"]]),
    "stratum_lint": ("Check all workflow invariants.", {}, lambda x: ["lint"]),
    "stratum_status": ("Project analytics (STATUS.md content).", {}, lambda x: ["status", "--stdout"]),
    "stratum_graph": ("Service dependency graph for a service ID or an api:/event: name.", {"target": "string"},
                      lambda x: ["graph", x["target"]]),
    "stratum_new": ("Create a document from its template.", {"type": "string", "title": "string", "kind": "string?",
                                                              "traces": "string?", "request": "string?"},
                    lambda x: ["new", x["type"], x["title"]] + (["--kind", x["kind"]] if x.get("kind") else [])
                    + (["--traces", x["traces"]] if x.get("traces") else []) + (["--request", x["request"]] if x.get("request") else [])),
    "stratum_propose": ("Propose draft documents for human approval (sets status proposed and proposed_at).",
                        {"ids": "string"}, lambda x: ["propose"] + x["ids"].replace(",", " ").split()),
    "stratum_mark": ("Agent-allowed status transitions (in-progress, in-review, done, blocked, answered, ...).",
                     {"id": "string", "status": "string"}, lambda x: ["mark", x["id"], x["status"]]),
}


def cmd_mcp(p, a):
    import contextlib
    import io
    root = str(p.root)

    def schema(spec):
        props, req = {}, []
        for k, t in spec.items():
            props[k] = {"type": "string"}
            if not t.endswith("?"):
                req.append(k)
        return {"type": "object", "properties": props, "required": req}

    def send(obj):
        sys.__stdout__.write(json.dumps(obj, ensure_ascii=False) + "\n")
        sys.__stdout__.flush()

    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except ValueError:
            send({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "parse error"}})
            continue
        mid, method, params = msg.get("id"), msg.get("method"), msg.get("params") or {}
        if mid is None:
            continue
        if method == "initialize":
            send({"jsonrpc": "2.0", "id": mid, "result": {
                "protocolVersion": params.get("protocolVersion", "2025-06-18"),
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {"name": "stratum", "version": VERSION},
                "instructions": "Stratum workflow tools. Approval is human-only and is not exposed here."}})
        elif method == "ping":
            send({"jsonrpc": "2.0", "id": mid, "result": {}})
        elif method == "tools/list":
            send({"jsonrpc": "2.0", "id": mid, "result": {"tools": [
                {"name": n, "description": d_, "inputSchema": schema(s_)} for n, (d_, s_, _) in MCP_TOOLS.items()]}})
        elif method == "tools/call":
            name, args = params.get("name"), params.get("arguments") or {}
            if name not in MCP_TOOLS:
                send({"jsonrpc": "2.0", "id": mid, "error": {"code": -32602, "message": f"unknown tool {name}"}})
                continue
            try:
                argv = MCP_TOOLS[name][2](args)
                buf = io.StringIO()
                with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
                    try:
                        code = main(["--root", root] + argv)
                    except SystemExit as e:
                        code = e.code if isinstance(e.code, int) else 2
                send({"jsonrpc": "2.0", "id": mid, "result": {"content": [{"type": "text", "text": buf.getvalue()}],
                                                              "isError": bool(code)}})
            except (KeyError, TypeError) as e:
                send({"jsonrpc": "2.0", "id": mid, "error": {"code": -32602, "message": f"bad arguments: {e}"}})
        else:
            send({"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": f"method not found: {method}"}})
    return 0


# =====================================================================================
# CLI
# =====================================================================================

def build_parser():
    ap = argparse.ArgumentParser(prog="stratum", description="Stratum: documentation-first, approval-gated agentic workflow.")
    ap.add_argument("--version", action="version", version=f"stratum {VERSION}")
    ap.add_argument("--root", help="project root (default: nearest parent with .stratum/)")
    sp = ap.add_subparsers(dest="cmd", required=True)

    s = sp.add_parser("init", help="wire Stratum into this repository (adapters, docs tree, hooks, CI)")
    s.add_argument("--tools", default="", help="comma list of tool ids (`stratum tools list`), `auto` (detect) or `all`; "
                                               "default agents,claude")
    s.add_argument("--hooks", action="store_true", help="install the git pre-commit hook")
    s.add_argument("--ci", choices=["github", "gitlab"], help="install CI pipelines")

    s = sp.add_parser("new", help="create a document from its template with the next ID")
    s.add_argument("type", help="any document type (`stratum lifecycle` lists them): vision, capability, requirement, "
                                "nfr, adr, component, domain, contract, ux-flow, work, test-plan, readiness, release, ...")
    s.add_argument("title")
    s.add_argument("--kind", help="work: feature|bugfix|improvement|dependency|performance|security|migration|infra|hotfix|docs; "
                                  "analysis: domain|feasibility|capacity|postmortem|...; architecture: overview|data|security; "
                                  "nfr: its category")
    s.add_argument("--traces", default="", help="comma-separated upstream IDs")
    s.add_argument("--request", help="work: the user's request, verbatim")
    s.add_argument("--priority", help="must|should|could|wont")
    s.add_argument("--owner")
    s.add_argument("--blocks", default="", help="question: IDs this question blocks")
    s.add_argument("--affects", default="", help="change: IDs this change affects")
    s.add_argument("--tier", type=int, default=None, help="task/work tier 0-3 (default: from the work kind)")
    s.add_argument("--ns", help="ID namespace override, e.g. PAY")
    s.add_argument("--component", help="scoped layout: the component this document belongs to (name or ID)")
    s.add_argument("--domain", help="scoped layout: domain of a new component/domain, or of a domain-level document")
    s.add_argument("--module", help="scoped layout: module inside the component")
    s.add_argument("--platform", action="store_true", help="scoped layout: a platform-wide document")
    s.add_argument("--name", help="component/domain: short folder name (default: from the title)")
    s.add_argument("--horizon", help="vision/goal/capability/requirement: now|next|later|someday")

    s = sp.add_parser("validation", help="create a spec/code validation report for a task or work item")
    s.add_argument("target")
    s.add_argument("--kind", choices=["spec", "code", "doc-review", "walkthrough", "test-first"], required=True)
    s.add_argument("--validator", help="who/what validates (must differ from the assignee)")

    s = sp.add_parser("lint", help="check every workflow invariant")
    s.add_argument("--strict", action="store_true", help="warnings fail too")
    s.add_argument("--json", action="store_true")
    s.add_argument("--base", help="git ref; also verify the approval log is append-only since it")
    s.add_argument("--ci", action="store_true", help="respect [ci] mode (warn = never fail)")
    s.add_argument("--domain", help="only report issues of documents in this domain")

    s = sp.add_parser("status", help="regenerate STATUS.md (project analytics)")
    s.add_argument("--check", action="store_true", help="exit 1 if STATUS.md is out of date")
    s.add_argument("--stdout", action="store_true")
    s.add_argument("--ci", action="store_true")

    sp.add_parser("next", help="tell the agent/human what to do next")
    s = sp.add_parser("gate", help="show layer exit gates")
    s.add_argument("layer", nargs="?", type=int, choices=range(0, 6))
    sp.add_parser("index", help="regenerate .stratum/memory/index.md")
    for name, h in (("trace", "show why a document exists and what depends on it"),
                    ("impact", "list everything downstream of a document"),
                    ("show", "show one document's state"), ("check", "is this document ready for approval?"),
                    ("hash", "print a document's content hash")):
        s = sp.add_parser(name, help=h)
        s.add_argument("id")
        if name == "impact":
            s.add_argument("--what-if", action="store_true",
                           help="before changing it: decisions, tests, components and owners affected")

    s = sp.add_parser("scope", help="verify changed files stay inside a task/work item's scope")
    s.add_argument("id", nargs="?", help="task or work item (default: from the branch name)")
    s.add_argument("--base", help="git ref to diff against, e.g. origin/main")
    s.add_argument("--ci", action="store_true")

    s = sp.add_parser("deps", help="dependency governance")
    s.add_argument("what", choices=["check"])
    s.add_argument("--item", help="governing work item or task (default: from the branch name)")
    s.add_argument("--base", help="git ref to compare with (default origin/main or main)")
    s.add_argument("--ci", action="store_true")

    s = sp.add_parser("pr", help="pull-request helpers")
    s.add_argument("what", choices=["body", "title", "branch"])
    s.add_argument("id")
    s.add_argument("--base")
    s.add_argument("--out", help="write the body to a file (e.g. for `gh pr create --body-file`)")

    s = sp.add_parser("owner", help="which service and documents govern these files?")
    s.add_argument("paths", nargs="+")
    sp.add_parser("scan", help="inventory the repository for brownfield onboarding (.stratum/memory/inventory.md)")
    s = sp.add_parser("propose", help="propose draft documents for human approval (sets proposed_at)")
    s.add_argument("ids", nargs="+")
    s.add_argument("--author", help="who drafted it (used for separation of duties)")
    s.add_argument("--restart", action="store_true", help="restart the comment period")
    s = sp.add_parser("mark", help="agent-allowed status transitions with their checks")
    s.add_argument("id")
    s.add_argument("status")
    s.add_argument("--assignee")
    s = sp.add_parser("renumber", help="change a document ID and update every reference; --fix-duplicates after merges")
    s.add_argument("old", nargs="?")
    s.add_argument("new", nargs="?")
    s.add_argument("--fix-duplicates", action="store_true")
    s.add_argument("--base")
    s.add_argument("--force", action="store_true", help="allow renumbering documents that have approvals")
    s = sp.add_parser("search", help="full-text search over documents (and the registry)")
    s.add_argument("query")
    s.add_argument("--type")
    s.add_argument("--domain")
    s.add_argument("--limit", type=int, default=10)
    s.add_argument("--json", action="store_true")
    s = sp.add_parser("publish", help="export this repository's catalog for the registry")
    s.add_argument("--out")
    s.add_argument("--to-registry", action="store_true")
    s = sp.add_parser("registry", help="registry repository: init | build")
    s.add_argument("what", choices=["init", "build"])
    s.add_argument("--strict", action="store_true")
    s = sp.add_parser("graph", help="service dependency graph (local + registry)")
    s.add_argument("target", nargs="?", help="service ID or api:/event: name")
    s.add_argument("--domain")
    s.add_argument("--format", choices=["text", "mermaid"], default="text")
    s = sp.add_parser("contracts", help="API/event contract governance")
    s.add_argument("what", choices=["check"])
    s.add_argument("--base")
    s.add_argument("--item")
    s.add_argument("--ci", action="store_true")
    s = sp.add_parser("catalog", help="export the service catalog")
    s.add_argument("what", choices=["export"])
    s.add_argument("--format", choices=["backstage", "json"], default="backstage")
    s.add_argument("--out")
    s = sp.add_parser("fitness", help="run architecture fitness functions")
    s.add_argument("what", choices=["run"])
    s.add_argument("--adr")
    s.add_argument("--id")
    s.add_argument("--ci", action="store_true")
    s = sp.add_parser("slo", help="import SLO actuals from monitoring")
    s.add_argument("what", choices=["import"])
    s.add_argument("file")
    s = sp.add_parser("initiative", help="cross-repository initiative progress")
    s.add_argument("what", choices=["status"])
    s.add_argument("id")
    s = sp.add_parser("audit", help="export approval and validation evidence")
    s.add_argument("what", choices=["export"])
    s.add_argument("--since")
    s.add_argument("--format", choices=["md", "json"], default="md")
    s.add_argument("--out")
    s = sp.add_parser("metrics", help="delivery and agent-quality metrics")
    s.add_argument("--json", action="store_true")
    sp.add_parser("mcp", help="serve the agent-safe commands over MCP (stdio)")
    s = sp.add_parser("route", help="infer what a message is about: intent, skill, related documents, code areas")
    s.add_argument("message")
    s.add_argument("--json", action="store_true")
    sp.add_parser("sync", help="re-wire the enabled tools: skills, subagents, pointers, MCP and hook configs")
    s = sp.add_parser("tools", help="AI tool integrations: list | detect | add <ids> | remove <ids> | custom <name>")
    s.add_argument("action", nargs="?", choices=["list", "detect", "add", "remove", "custom"])
    s.add_argument("ids", nargs="*")
    s.add_argument("--json", action="store_true")
    s.add_argument("--repo-only", action="store_true", help="detect: ignore programs on PATH")
    s.add_argument("--instructions", help="custom: file that gets a pointer to AGENTS.md (e.g. MYTOOL.md)")
    s.add_argument("--skills", help="custom: folder the tool reads skills from")
    s.add_argument("--agents-dir", help="custom: folder for subagent/role files")
    s.add_argument("--agents-format", choices=["claude", "codex", "commandcode", "copilot", "markdown"])
    s.add_argument("--mcp-file", help="custom: MCP config file (project-relative)")
    s.add_argument("--mcp-format", choices=["mcpServers", "vscode", "codex", "opencode"])
    s = sp.add_parser("mcp-config", help="print the MCP server config snippet for any tool")
    s.add_argument("--format", default="json", help="json (mcpServers) | vscode | codex | opencode | <tool id>")
    s.add_argument("--absolute", action="store_true", help="absolute script path (for global/user-level MCP configs)")
    s.add_argument("--python", help="interpreter to write, e.g. python3, python, 'py -3'")
    s = sp.add_parser("prompt", help="print a bootstrap prompt for chat-only tools (rules + current state)")
    s.add_argument("--no-status", action="store_true")
    s = sp.add_parser("doctor", help="check the installation: engine, git hook, CI, CODEOWNERS, every wired tool")
    s.add_argument("--json", action="store_true")
    s = sp.add_parser("lifecycle", help="the 16 stages with the documents present for each (whole project or one component)")
    s.add_argument("--component")
    s = sp.add_parser("map", help="capability map by horizon (now/next/later/someday) with dependencies and runway")
    s.add_argument("--json", action="store_true")
    s = sp.add_parser("codeowners", help="CODEOWNERS lines from domain/component owners")
    s.add_argument("--governance", help="owner of governance/ and .stratum/, e.g. @cto")
    s.add_argument("--write", action="store_true", help="write .github/CODEOWNERS")
    s = sp.add_parser("migrate", help="migrate layout --to scoped: move documents into product/component folders")
    s.add_argument("what", choices=["layout"])
    s.add_argument("--to", default="scoped", choices=["scoped"])
    s.add_argument("--dry-run", action="store_true")
    s = sp.add_parser("hook", help="agent-side hook entry (called by the tools' hook configs; reads JSON on stdin)")
    s.add_argument("event", choices=["session-start", "prompt", "guard"])
    s.add_argument("--agent", default="claude", help="claude | codex | commandcode | gemini | cursor | puku")

    s = sp.add_parser("approve", help="HUMAN ONLY: approve documents")
    s.add_argument("ids", nargs="+")
    s.add_argument("--packet", action="store_true", help="also approve every proposed document in the work item's packet")
    s.add_argument("--by")
    s.add_argument("--note")
    s.add_argument("--channel", choices=["terminal", "pr"], default="terminal")
    s.add_argument("--trusted-config", help="PR channel: config file from the trusted base branch")
    s.add_argument("--allow-unapproved-upstream", action="store_true")
    s = sp.add_parser("reject", help="HUMAN ONLY: reject a document")
    s.add_argument("id")
    s.add_argument("--by")
    s.add_argument("--note")
    s = sp.add_parser("supersede", help="HUMAN ONLY: mark OLD superseded by approved NEW")
    s.add_argument("old")
    s.add_argument("new")
    s.add_argument("--by")
    s.add_argument("--note")
    return ap


COMMANDS = {"init": cmd_init, "new": cmd_new, "validation": cmd_validation, "lint": cmd_lint, "status": cmd_status,
            "next": cmd_next, "gate": cmd_gate, "index": cmd_index, "trace": cmd_trace, "impact": cmd_impact,
            "show": cmd_show, "check": cmd_check, "hash": cmd_hash, "scope": cmd_scope, "deps": cmd_deps,
            "pr": cmd_pr, "owner": cmd_owner, "scan": cmd_scan, "route": cmd_route,
            "propose": cmd_propose, "mark": cmd_mark, "renumber": cmd_renumber, "search": cmd_search,
            "publish": cmd_publish, "registry": cmd_registry, "graph": cmd_graph, "contracts": cmd_contracts,
            "catalog": cmd_catalog, "fitness": cmd_fitness, "slo": cmd_slo, "initiative": cmd_initiative,
            "audit": cmd_audit, "metrics": cmd_metrics, "mcp": cmd_mcp, "sync": cmd_sync, "tools": cmd_tools,
            "mcp-config": cmd_mcp_config, "prompt": cmd_prompt, "doctor": cmd_doctor, "approve": cmd_approve,
            "lifecycle": cmd_lifecycle, "map": cmd_map, "codeowners": cmd_codeowners, "migrate": cmd_migrate,
            "reject": cmd_reject, "supersede": cmd_supersede}


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
        except Exception:
            pass
    args = build_parser().parse_args(argv)
    if args.cmd == "hook":
        return run_hook(args)
    if args.cmd == "mcp" and not args.root:
        try:
            find_root()
        except StratumError:
            args.root = _script_root()
    try:
        return COMMANDS[args.cmd](Project(args.root), args) or 0
    except StratumError as e:
        eprint(f"stratum: {e}")
        return 2
    except KeyboardInterrupt:
        eprint("\naborted")
        return 130


if __name__ == "__main__":
    sys.exit(main())
