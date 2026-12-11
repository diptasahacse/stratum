#!/usr/bin/env python3
"""
Install (or upgrade) Stratum in any repository - new or existing - for any AI coding tool. Standard library only.

    python3 install.py <repo> [--tools auto | all | claude,codex,commandcode,gemini,cursor,copilot,opencode,...]
                              [--ci github|gitlab] [--hooks] [--dry-run]
    python3 install.py <repo> --upgrade
    python3 install.py --global-skill            # put the `stratum-setup` skill in your user-level skill folders,
                                                 # then say "set up Stratum here" in any repository, in any tool

Fresh install:
  - copies kit/.stratum into the repository
  - runs `stratum init`: merges a Stratum block into AGENTS.md (your existing content is kept), wires the chosen
    AI tools (skills, subagents, pointers, MCP server, guard + session hooks), creates the docs/ tree, the
    constitution draft, STATUS.md, and optionally the git hook and CI pipelines.
  - touches no source code. CI starts in "warn" mode, so nothing blocks the team on day one.
  - `--tools auto` (default) wires the tools found in the repository (.claude/, .codex/, .cursor/, ...) and on
    PATH (claude, codex, gemini, copilot, ...). AGENTS.md + .agents/skills are always written: every agent reads them.

Upgrade:
  - refreshes bin/, templates/, skills/, agents/, adapters/ and WORKFLOW.md, then re-wires the enabled tools
  - never touches config.toml, memory/, approvals.jsonl or docs/
  - built-in templates you edited are backed up as <name>.local-backup before being replaced
"""
import argparse
import filecmp
import importlib.util
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
KIT = HERE / "kit" / ".stratum"
KIT_ZIP = HERE / "kit.zip"  # plugin / extension / skill bundles ship the kit zipped (no nested SKILL.md files)
REFRESH = ["bin", "templates", "skills", "agents", "adapters"]


def ensure_kit():
    global KIT
    if KIT.is_dir() or not KIT_ZIP.exists():
        return
    import atexit
    import tempfile
    import zipfile
    tmp = Path(tempfile.mkdtemp(prefix="stratum-kit-"))
    atexit.register(shutil.rmtree, tmp, True)
    with zipfile.ZipFile(KIT_ZIP) as zf:
        for m in zf.infolist():
            t = (tmp / m.filename).resolve()
            if tmp.resolve() not in t.parents and t != tmp.resolve():
                sys.exit(f"install.py: unsafe path in kit.zip: {m.filename}")
        zf.extractall(tmp)
    KIT = tmp / ".stratum"


def engine():
    """The kit's engine as a module (tool profiles, detection)."""
    spec = importlib.util.spec_from_file_location("stratum_engine", KIT / "bin" / "stratum.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def upgrade(dst: Path):
    for sub in REFRESH:
        src_dir, dst_dir = KIT / sub, dst / sub
        for src in src_dir.rglob("*"):
            if src.is_dir() or "__pycache__" in src.parts or src.suffix == ".pyc":
                continue
            rel = src.relative_to(src_dir)
            target = dst_dir / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            if target.exists() and not filecmp.cmp(src, target, shallow=False):
                if sub == "templates":
                    shutil.copyfile(target, target.with_name(target.name + ".local-backup"))
                    print(f"  backed up your edited template: {target.name}.local-backup")
            shutil.copyfile(src, target)
    shutil.copyfile(KIT / "WORKFLOW.md", dst / "WORKFLOW.md")
    for keep in ("config.toml", "approvals.jsonl"):
        if not (dst / keep).exists():
            shutil.copyfile(KIT / keep, dst / keep)
    if not (dst / "memory").exists():
        shutil.copytree(KIT / "memory", dst / "memory")


def plan(target: Path, tools_arg: str, a):
    """Print what an install would create or change, without changing anything."""
    eng = engine()
    report = []
    tools = eng.parse_tools(tools_arg, target, {}, report)
    profiles = eng.tool_profiles({})
    rows = []
    n_skills = len(list((KIT / "skills").glob("*/SKILL.md")))
    n_roles = len(list((KIT / "agents").glob("*.md")))

    def add(rel, what):
        rows.append(("change" if (target / rel).exists() else "create", rel, what))
    add(".stratum/", "engine, config, templates, skills, roles, memory, approval log")
    add("AGENTS.md", "Stratum block (existing content kept)")
    add("docs/", "document tree + draft constitution CON-0001")
    add("STATUS.md", "generated project status")
    add(".gitattributes", "union merge for .stratum/approvals.jsonl")
    for t in tools:
        prof = profiles[t]
        for f in prof.get("pointer", {}):
            add(f, f"{prof['name']}: pointer block to AGENTS.md")
        if prof.get("context_setting"):
            add(".gemini/settings.json", "context.fileName includes AGENTS.md")
        if prof.get("aider"):
            add(".aider.conf.yml", "read: AGENTS.md")
        if prof.get("skills"):
            add(prof["skills"] + "/", f"{prof['name']}: {n_skills} stratum-* skills")
        if prof.get("agents"):
            add(prof["agents"]["dir"] + "/", f"{prof['name']}: {n_roles} stratum-* subagents")
        if prof.get("mcp"):
            add(prof["mcp"]["file"], f"{prof['name']}: `stratum` MCP server entry")
        if prof.get("hooks"):
            add(prof["hooks"]["file"], f"{prof['name']}: guard + session hooks")
    if a.hooks:
        add(".githooks/pre-commit", "git pre-commit hook (lint, status) + core.hooksPath")
    if a.ci == "github":
        add(".github/workflows/stratum.yml", "CI checks (warn mode)")
        add(".github/workflows/stratum-approve.yml", "PR-comment approvals")
    print(f"Dry run for {target} - nothing was changed.")
    for line in report:
        print(f"  {line}")
    print(f"  tools: {', '.join(tools)}\n")
    seen = set()
    for kind, rel, what in rows:
        if rel in seen:
            continue
        seen.add(rel)
        print(f"  {kind:6}  {rel:40} {what}")
    print("\nNo source code is touched. Run again without --dry-run to install.")


def find_setup_skill():
    if HERE.name == "installer" and (HERE.parent / "SKILL.md").exists():
        return HERE.parent  # running from inside the bundled skill
    cand = HERE / "integrations" / "plugin" / "skills" / "stratum-setup"
    return cand if (cand / "SKILL.md").exists() else None


def global_skill(dirs_arg):
    src = find_setup_skill()
    if not src:
        sys.exit("install.py: the stratum-setup skill is missing - run `python3 scripts/build_integrations.py` first.")
    home = Path.home()
    if dirs_arg:
        dirs = [Path(os.path.expanduser(d.strip())) for d in dirs_arg.split(",") if d.strip()]
    else:
        dirs = [home / ".agents" / "skills"]  # Codex, Gemini CLI, Copilot, Cursor, OpenCode, Command Code, Windsurf...
        if (home / ".claude").exists() or shutil.which("claude"):
            dirs.append(home / ".claude" / "skills")  # Claude Code reads only its own folder
        if (home / ".kiro").exists():
            dirs.append(home / ".kiro" / "skills")
        if (home / ".puku-cli").exists() or shutil.which("puku-cli"):
            dirs.append(home / ".puku-cli" / "skills")  # Puku CLI reads only its own folder
    for d in dirs:
        tgt = d / "stratum-setup"
        if tgt.exists():
            shutil.rmtree(tgt)
        shutil.copytree(src, tgt, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        print(f"stratum-setup skill -> {tgt}")
    print("\nIn any repository, open your AI tool and say e.g. \"set up Stratum here\" (or \"Stratum upgrade koro\").\n"
          "The skill previews the changes, asks you, then installs. Re-run this command to update the skill.")


def main():
    ap = argparse.ArgumentParser(description="Install or upgrade Stratum in a repository, for any AI coding tool.")
    ap.add_argument("target", nargs="?", help="path to the repository")
    ap.add_argument("--tools", default="auto",
                    help="auto (detect, default), all, or a comma list of tool ids: agents, claude, claude-plugin, "
                         "codex, commandcode, puku, gemini, gemini-extension, cursor, copilot, opencode, kiro, windsurf, "
                         "cline, aider (see `stratum tools list`)")
    ap.add_argument("--ci", choices=["github", "gitlab"], help="install CI pipelines (warn mode by default)")
    ap.add_argument("--hooks", action="store_true", help="install the git pre-commit hook")
    ap.add_argument("--upgrade", action="store_true", help="refresh an existing installation")
    ap.add_argument("--dry-run", action="store_true", help="show what would be created or changed, change nothing")
    ap.add_argument("--global-skill", action="store_true",
                    help="install the stratum-setup skill into your user-level skill folders (no repository needed)")
    ap.add_argument("--skill-dirs", help="with --global-skill: comma list of folders instead of the defaults")
    a = ap.parse_args()
    ensure_kit()
    if not KIT.is_dir():
        sys.exit(f"install.py: Stratum kit not found next to {Path(__file__).name}")

    if a.global_skill:
        global_skill(a.skill_dirs)
        if not a.target:
            return
    if not a.target:
        ap.error("give the repository path (or --global-skill)")
    target = Path(a.target).resolve()
    if not target.is_dir():
        sys.exit(f"install.py: {target} is not a directory")
    dst = target / ".stratum"

    if a.dry_run:
        if a.upgrade:
            print(f"Dry run: upgrade would refresh {', '.join(REFRESH)} and WORKFLOW.md in {dst}, then re-wire the "
                  f"enabled tools. config.toml, memory/, approvals.jsonl and docs/ are never touched.")
        else:
            plan(target, a.tools, a)
        return
    if dst.exists() and not a.upgrade:
        sys.exit(f"install.py: {dst} already exists. Use --upgrade to refresh it (your config, memory, "
                 f"approvals and docs are kept).")
    if a.upgrade:
        if not dst.exists():
            sys.exit("install.py: nothing to upgrade - run without --upgrade first.")
        print(f"Upgrading Stratum in {target}")
        upgrade(dst)
        cmd = [sys.executable, str(dst / "bin" / "stratum.py"), "--root", str(target), "sync"]
    else:
        print(f"Installing Stratum into {target}")
        shutil.copytree(KIT, dst, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        cmd = [sys.executable, str(dst / "bin" / "stratum.py"), "--root", str(target), "init", "--tools", a.tools]
        if a.hooks:
            cmd.append("--hooks")
        if a.ci:
            cmd += ["--ci", a.ci]
    r = subprocess.run(cmd)
    if r.returncode != 0:
        sys.exit(r.returncode)
    if a.upgrade:
        print("\nUpgrade done. Check it with:  python3 .stratum/bin/stratum.py doctor")
        return
    print("""
Next steps
  1. Open your AI tool in the repository and just talk to it (no commands needed),
     e.g. "set up Stratum for this project" - it will run onboarding.
  2. Review and approve the constitution:  python3 .stratum/bin/stratum.py approve CON-0001
  3. Existing codebase? Onboarding scans it and documents what exists before any change.
  4. Commit .stratum/, docs/, AGENTS.md, STATUS.md and the tool folders. Protect them with CODEOWNERS
     (.stratum/adapters/CODEOWNERS.example).
  5. Check the installation any time:  python3 .stratum/bin/stratum.py doctor
Tip: alias stratum="python3 .stratum/bin/stratum.py"   (Windows: doskey stratum=py .stratum\\bin\\stratum.py $*)
""")


if __name__ == "__main__":
    main()
