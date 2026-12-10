#!/usr/bin/env python3
"""
Build the in-tool packages from the kit, so installing Stratum is one step in any AI tool.

    python3 scripts/build_integrations.py [--repo OWNER/NAME] [--check]

Generates (do not edit these by hand):
  integrations/plugin/              Claude Code plugin (.claude-plugin/plugin.json) and Agent Plugins 1.0 package
                                    (plugin.json) for Copilot CLI and Codex: skills, subagents, hooks
  integrations/gemini/              Gemini CLI extension: gemini-extension.json, skills, hooks
  .claude-plugin/marketplace.json   marketplace for Claude Code (Copilot CLI reads it too)
  .agents/plugins/marketplace.json  marketplace for Codex
  get-stratum.py                    REPO constant

--repo  where the Stratum repository is published (default: the REPO already in get-stratum.py)
--check exit 1 if the committed packages differ from what the kit would generate (use in CI)
"""
import argparse
import filecmp
import io
import json
import re
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KIT = ROOT / "kit" / ".stratum"
TPL = Path(__file__).resolve().parent / "integration_templates"
DESCRIPTION = ("Documentation-first, human-approved agentic workflow for enterprise-scale software: vision, analysis, "
               "NFRs, architecture and decisions documented and approved before code; every change (feature, bug, "
               "refactor, upgrade, optimisation) becomes a validated pull request.")
KEYWORDS = ["workflow", "sdlc", "architecture", "requirements", "nfr", "adr", "approval", "governance", "enterprise",
            "agents-md"]


def version():
    m = re.search(r'^VERSION = "([^"]+)"', (KIT / "bin" / "stratum.py").read_text(encoding="utf-8"), re.M)
    return m.group(1)


def current_repo():
    m = re.search(r'^REPO = "([^"]+)"', (ROOT / "get-stratum.py").read_text(encoding="utf-8"), re.M)
    return m.group(1) if m else "your-org/stratum"


def fill(text, ver, repo):
    return text.replace("{{VERSION}}", ver).replace("{{REPO}}", repo)


def write(path: Path, text: str, mode=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="")
    if mode:
        path.chmod(mode)


def jdump(obj):
    return json.dumps(obj, indent=2, ensure_ascii=False) + "\n"


def kit_zip(dest: Path):
    """The kit, zipped: deterministic bytes, and no nested SKILL.md files for tools that scan skills recursively."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for f in sorted(KIT.rglob("*")):
            if f.is_dir() or "__pycache__" in f.parts or f.suffix == ".pyc" or f.name == "enabled.json":
                continue
            info = zipfile.ZipInfo(".stratum/" + f.relative_to(KIT).as_posix(), date_time=(2020, 1, 1, 0, 0, 0))
            info.external_attr = (0o755 if f.suffix == ".py" or f.name == "pre-commit" else 0o644) << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            zf.writestr(info, f.read_bytes())
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(buf.getvalue())


def setup_skill(dest: Path, ver, repo):
    write(dest / "SKILL.md", fill((TPL / "SKILL.setup.md").read_text(encoding="utf-8"), ver, repo))
    (dest / "installer").mkdir(parents=True, exist_ok=True)
    shutil.copyfile(ROOT / "install.py", dest / "installer" / "install.py")
    kit_zip(dest / "installer" / "kit.zip")


def skills(dest: Path, ver, repo):
    for sk in sorted((KIT / "skills").iterdir()):
        if (sk / "SKILL.md").exists():
            shutil.copytree(sk, dest / sk.name, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    setup_skill(dest / "stratum-setup", ver, repo)


def chain(script, args):
    tail = f'"{script}" {args}'
    return f"python3 {tail} || python {tail} || py -3 {tail} || exit 0"


def build_plugin(out: Path, ver, repo):
    url = f"https://github.com/{repo}"
    roles = sorted((KIT / "agents").glob("*.md"))
    skills(out / "skills", ver, repo)
    (out / "claude" / "agents").mkdir(parents=True, exist_ok=True)
    for r in roles:
        shutil.copyfile(r, out / "claude" / "agents" / r.name)
    write(out / ".claude-plugin" / "plugin.json", jdump({
        "name": "stratum", "displayName": "Stratum", "version": ver, "description": DESCRIPTION,
        "author": {"name": "Stratum maintainers"}, "homepage": url, "repository": url, "license": "MIT",
        "keywords": KEYWORDS,
        "agents": [f"./claude/agents/{r.name}" for r in roles],
        "hooks": "./claude/hooks.json"}))
    # Agent Plugins 1.0 portable manifest (Codex, Copilot CLI): skills/ is discovered by convention.
    write(out / "plugin.json", jdump({
        "$schema": "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json",
        "name": "stratum", "version": ver, "description": DESCRIPTION}))
    hook = "${CLAUDE_PLUGIN_ROOT}/scripts/stratum_hook.py"

    def h(event, timeout):
        return {"type": "command", "command": chain(hook, f"{event} --agent claude"), "timeout": timeout}
    write(out / "claude" / "hooks.json", jdump({"hooks": {
        "SessionStart": [{"hooks": [h("session-start", 30)]}],
        "UserPromptSubmit": [{"hooks": [h("prompt", 15)]}],
        "PreToolUse": [{"matcher": "Write|Edit|MultiEdit|NotebookEdit|Bash|PowerShell", "hooks": [h("guard", 15)]}],
    }}))
    write(out / "scripts" / "stratum_hook.py", fill((TPL / "stratum_hook.py").read_text(encoding="utf-8"), ver, repo),
          0o755)
    shutil.copyfile(TPL / "assets" / "icon.png", out / ".claude-plugin" / "icon.png")
    write(out / "README.md", fill((TPL / "README.plugin.md").read_text(encoding="utf-8"), ver, repo))
    shutil.copyfile(ROOT / "LICENSE", out / "LICENSE")


def build_gemini(out: Path, ver, repo):
    skills(out / "skills", ver, repo)
    write(out / "gemini-extension.json", jdump({
        "name": "stratum", "version": ver, "description": DESCRIPTION, "contextFileName": "STRATUM.md"}))
    write(out / "STRATUM.md", (TPL / "STRATUM.gemini.md").read_text(encoding="utf-8"))
    hook = "${extensionPath}/scripts/stratum_hook.py"

    def g(event, name, ms):
        return {"name": name, "type": "command", "command": chain(hook, f"{event} --agent gemini"), "timeout": ms}
    write(out / "hooks" / "hooks.json", jdump({"hooks": {
        "SessionStart": [{"hooks": [g("session-start", "stratum-context", 30000)]}],
        "BeforeTool": [{"matcher": "write_file|replace|run_shell_command",
                        "hooks": [g("guard", "stratum-guard", 15000)]}],
    }}))
    write(out / "scripts" / "stratum_hook.py", fill((TPL / "stratum_hook.py").read_text(encoding="utf-8"), ver, repo),
          0o755)
    write(out / "README.md", fill((TPL / "README.gemini.md").read_text(encoding="utf-8"), ver, repo))
    shutil.copyfile(ROOT / "LICENSE", out / "LICENSE")


def build_marketplaces(root: Path, ver, repo):
    write(root / ".claude-plugin" / "marketplace.json", jdump({
        "name": "stratum",
        "owner": {"name": "Stratum maintainers", "url": f"https://github.com/{repo}"},
        "description": "Stratum: documentation-first, human-approved agentic workflow for any repository.",
        "plugins": [{"name": "stratum", "source": "./integrations/plugin", "description": DESCRIPTION,
                     "category": "development", "tags": KEYWORDS[:6]}]}))
    write(root / ".agents" / "plugins" / "marketplace.json", jdump({
        "name": "stratum",
        "interface": {"displayName": "Stratum"},
        "plugins": [{"name": "stratum", "source": {"source": "local", "path": "./integrations/plugin"},
                     "policy": {"installation": "AVAILABLE", "authentication": "ON_INSTALL"},
                     "category": "Productivity"}]}))


def build_all(root: Path, repo):
    ver = version()
    build_plugin(root / "integrations" / "plugin", ver, repo)
    build_gemini(root / "integrations" / "gemini", ver, repo)
    build_marketplaces(root, ver, repo)
    return ver


GENERATED = ["integrations/plugin", "integrations/gemini", ".claude-plugin/marketplace.json",
             ".agents/plugins/marketplace.json"]


def same_file(x: Path, y: Path):
    """Byte-equal, or for zips: the same members with the same contents (zlib builds compress differently)."""
    if filecmp.cmp(x, y, shallow=False):
        return True
    if x.suffix != ".zip":
        return False
    try:
        with zipfile.ZipFile(x) as zx, zipfile.ZipFile(y) as zy:
            return sorted((i.filename, i.CRC, i.file_size) for i in zx.infolist()) == \
                sorted((i.filename, i.CRC, i.file_size) for i in zy.infolist())
    except zipfile.BadZipFile:
        return False


def diff_trees(a: Path, b: Path):
    out = []
    if a.is_file() or b.is_file():
        if not (a.is_file() and b.is_file() and same_file(a, b)):
            out.append(str(b))
        return out
    fa = {p.relative_to(a).as_posix() for p in a.rglob("*") if p.is_file()} if a.exists() else set()
    fb = {p.relative_to(b).as_posix() for p in b.rglob("*") if p.is_file()} if b.exists() else set()
    for rel in sorted(fa ^ fb):
        out.append(rel)
    for rel in sorted(fa & fb):
        if not same_file(a / rel, b / rel):
            out.append(rel)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    ap.add_argument("--repo", help="OWNER/NAME where Stratum is published")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    repo = a.repo or current_repo()
    if not re.fullmatch(r"[\w.-]+/[\w.-]+", repo):
        sys.exit(f"--repo must look like OWNER/NAME, got {repo!r}")
    if a.check:
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            build_all(tmp, repo)
            bad = []
            for rel in GENERATED:
                bad += [f"{rel}: {x}" for x in diff_trees(tmp / rel, ROOT / rel)]
        if bad:
            print("Integration packages are out of date - run `python3 scripts/build_integrations.py`:")
            for b in bad[:40]:
                print(f"  {b}")
            return 1
        print("Integration packages are up to date.")
        return 0
    for rel in ("integrations/plugin", "integrations/gemini"):
        if (ROOT / rel).exists():
            shutil.rmtree(ROOT / rel)
    ver = build_all(ROOT, repo)
    gs = ROOT / "get-stratum.py"
    gs.write_text(re.sub(r'^REPO = "[^"]*"', f'REPO = "{repo}"', gs.read_text(encoding="utf-8"), count=1, flags=re.M),
                  encoding="utf-8")
    print(f"Built Stratum {ver} packages for {repo}:")
    for rel in GENERATED:
        print(f"  {rel}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
