#!/usr/bin/env python3
"""Stratum hook launcher (plugin / extension). Runs the repository's own engine when the repository uses Stratum;
otherwise stays silent. It always exits 0 and answers in JSON, so it can never block the agent by accident."""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

BUNDLED_VERSION = "{{VERSION}}"
PROJECT_ENV = ("CLAUDE_PROJECT_DIR", "GEMINI_PROJECT_DIR", "COMMANDCODE_PROJECT_DIR")


def find_root():
    for env in PROJECT_ENV:
        v = os.environ.get(env)
        if v and (Path(v) / ".stratum" / "bin" / "stratum.py").is_file():
            return Path(v)
    here = Path.cwd().resolve()
    for cand in [here, *here.parents]:
        if (cand / ".stratum" / "bin" / "stratum.py").is_file():
            return cand
    return None


def in_git_repo():
    here = Path.cwd().resolve()
    return any((c / ".git").exists() for c in [here, *here.parents])


def vtuple(v):
    return tuple(int(x) for x in re.findall(r"\d+", v)[:3])


def context(event, text):
    return json.dumps({"hookSpecificOutput": {"hookEventName": event, "additionalContext": text}})


def main():
    args = sys.argv[1:]
    event = args[0] if args else "guard"
    agent = args[args.index("--agent") + 1] if "--agent" in args and args.index("--agent") + 1 < len(args) else "claude"
    data = "" if sys.stdin is None or sys.stdin.isatty() else sys.stdin.read()
    root = find_root()
    if root is None:
        if event == "session-start" and in_git_repo():
            print(context("SessionStart", "[Stratum plugin] This repository does not use Stratum. If the user asks "
                                          "for the Stratum workflow here, use the stratum-setup skill (it previews "
                                          "and asks first). Otherwise ignore Stratum."))
        return 0
    engine = root / ".stratum" / "bin" / "stratum.py"
    r = subprocess.run([sys.executable, str(engine), "--root", str(root), "hook", event, "--agent", agent],
                       input=data, capture_output=True, text=True, timeout=60)
    out = r.stdout.strip()
    if event == "session-start":
        m = re.search(r'^VERSION = "([^"]+)"', engine.read_text(encoding="utf-8", errors="replace"), re.M)
        if m and vtuple(m.group(1)) < vtuple(BUNDLED_VERSION):
            note = (f"Stratum in this repository is {m.group(1)}; the plugin bundles {BUNDLED_VERSION}. Offer the "
                    f"user an upgrade with the stratum-setup skill (preview first).")
            try:
                obj = json.loads(out) if out else {"hookSpecificOutput": {"hookEventName": "SessionStart",
                                                                           "additionalContext": ""}}
                hso = obj.setdefault("hookSpecificOutput", {})
                hso["additionalContext"] = (hso.get("additionalContext", "") + "\n" + note).strip()
                out = json.dumps(obj)
            except ValueError:
                pass
    if out:
        print(out)
    return 0


if __name__ == "__main__":
    try:
        main()
    except Exception as e:  # noqa: BLE001 - never block the agent because of Stratum itself
        print(f"stratum hook launcher: {e}", file=sys.stderr)
    sys.exit(0)
