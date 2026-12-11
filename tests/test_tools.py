"""Tool integrations: wiring for every supported AI tool, agent-side hooks, plugins/extensions, bootstrap.

    python3 -m unittest tests.test_tools
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ENGINE = ".stratum/bin/stratum.py"

try:
    import tomllib
except ImportError:  # Python < 3.11
    tomllib = None


def run(cwd, *args, stdin=None, check=True, env=None):
    r = subprocess.run([sys.executable, *map(str, args)], cwd=str(cwd), input=stdin, capture_output=True, text=True,
                       env={**os.environ, **(env or {})})
    if check and r.returncode != 0:
        raise AssertionError(f"{args} failed ({r.returncode}):\n{r.stdout}\n{r.stderr}")
    return r


class Repo:
    def __init__(self, tools="all", markers=()):
        self.dir = Path(tempfile.mkdtemp(prefix="stratum-tools-"))
        subprocess.run(["git", "init", "-q"], cwd=self.dir, check=True)
        for m in markers:
            (self.dir / m).mkdir(parents=True, exist_ok=True)
        run(ROOT, "install.py", self.dir, "--tools", tools)

    def cli(self, *args, **kw):
        return run(self.dir, ENGINE, *args, **kw)

    def hook(self, event, agent, payload):
        return self.cli("hook", event, "--agent", agent, stdin=json.dumps(payload) if payload is not None else "")

    def json(self, rel):
        return json.loads((self.dir / rel).read_text(encoding="utf-8"))

    def close(self):
        shutil.rmtree(self.dir, ignore_errors=True)


class Wiring(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = Repo("all")

    @classmethod
    def tearDownClass(cls):
        cls.r.close()

    def test_every_tool_gets_its_files(self):
        d = self.r.dir
        expect = [".agents/skills/stratum-work/SKILL.md", "CLAUDE.md", ".claude/skills/stratum-router/SKILL.md",
                  ".claude/agents/stratum-validator.md", ".mcp.json", ".claude/settings.json",
                  ".codex/agents/stratum-validator.toml", ".codex/config.toml", ".codex/hooks.json",
                  ".commandcode/agents/stratum-validator.md", ".commandcode/settings.json",
                  ".gemini/settings.json", ".cursor/mcp.json", ".cursor/hooks.json",
                  ".github/copilot-instructions.md", ".github/agents/stratum-validator.agent.md", ".vscode/mcp.json",
                  "opencode.json", ".kiro/skills/stratum-work/SKILL.md", ".puku-cli/skills/stratum-work/SKILL.md",
                  ".puku-cli/agents/stratum-validator.md", ".puku-cli/settings.json", ".kiro/settings/mcp.json", ".aider.conf.yml"]
        for rel in expect:
            self.assertTrue((d / rel).exists(), rel)
        self.assertFalse((d / "GEMINI.md").exists(), "Gemini loads AGENTS.md through settings, no pointer file")

    def test_configs_parse_and_point_at_the_engine(self):
        self.assertEqual(self.r.json(".mcp.json")["mcpServers"]["stratum"]["args"][-2:], [ENGINE, "mcp"])
        self.assertEqual(self.r.json(".vscode/mcp.json")["servers"]["stratum"]["type"], "stdio")
        self.assertIn(ENGINE, self.r.json("opencode.json")["mcp"]["servers"]["stratum"]["command"])
        g = self.r.json(".gemini/settings.json")
        self.assertEqual(g["context"]["fileName"][0], "AGENTS.md")
        self.assertIn("BeforeTool", g["hooks"])
        self.assertIn("beforeShellExecution", self.r.json(".cursor/hooks.json")["hooks"])
        for rel in (".claude/settings.json", ".codex/hooks.json", ".commandcode/settings.json", ".puku-cli/settings.json"):
            self.assertIn("PreToolUse", self.r.json(rel)["hooks"], rel)
        if tomllib:
            cfg = tomllib.loads((self.r.dir / ".codex/config.toml").read_text(encoding="utf-8"))
            self.assertEqual(cfg["mcp_servers"]["stratum"]["args"][-1], "mcp")
            agent = tomllib.loads((self.r.dir / ".codex/agents/stratum-validator.toml").read_text(encoding="utf-8"))
            self.assertEqual(agent["name"], "stratum-validator")
            self.assertIn("validator", agent["developer_instructions"])

    def test_sync_is_idempotent_and_keeps_user_hooks(self):
        p = self.r.dir / ".claude/settings.json"
        data = json.loads(p.read_text(encoding="utf-8"))
        data["hooks"]["PreToolUse"].append({"matcher": "Bash", "hooks": [{"type": "command", "command": "my-lint"}]})
        data["permissions"] = {"allow": ["Bash(npm test)"]}
        p.write_text(json.dumps(data), encoding="utf-8")
        self.r.cli("sync")
        self.r.cli("sync")
        data = json.loads(p.read_text(encoding="utf-8"))
        cmds = [h["command"] for g in data["hooks"]["PreToolUse"] for h in g["hooks"]]
        self.assertEqual(sum("hook guard" in c for c in cmds), 1)
        self.assertIn("my-lint", cmds)
        self.assertEqual(data["permissions"], {"allow": ["Bash(npm test)"]})

    def test_tools_list_json(self):
        out = json.loads(self.r.cli("tools", "list", "--json").stdout)
        ids = {t["id"] for t in out["tools"]}
        for tid in ("claude", "codex", "commandcode", "gemini", "cursor", "copilot", "opencode", "kiro", "windsurf",
                    "cline", "aider", "claude-plugin", "gemini-extension", "puku"):
            self.assertIn(tid, ids)
        self.assertEqual(out["aliases"]["amp"], "agents")

    def test_mcp_config_formats(self):
        j = json.loads(self.r.cli("mcp-config").stdout)
        self.assertIn("stratum", j["mcpServers"])
        a = json.loads(self.r.cli("mcp-config", "--absolute", "--python", "py -3").stdout)["mcpServers"]["stratum"]
        self.assertEqual(a["command"], "py")
        self.assertTrue(Path(a["args"][1]).is_absolute())
        self.assertIn("[mcp_servers.stratum]", self.r.cli("mcp-config", "--format", "codex").stdout)
        self.assertIn("servers", json.loads(self.r.cli("mcp-config", "--format", "vscode").stdout))

    def test_prompt_and_doctor(self):
        out = self.r.cli("prompt").stdout
        self.assertIn("Hard rules", out)
        self.assertIn("If you cannot run commands", out)
        rep = json.loads(self.r.cli("doctor", "--json", check=False).stdout)
        tool_checks = {c["check"]: c["level"] for c in rep if c["check"].startswith("Tool ")}
        self.assertEqual(tool_checks.get("Tool claude"), "ok")
        self.assertEqual(tool_checks.get("Tool codex"), "ok")


class Hooks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = Repo("agents")

    @classmethod
    def tearDownClass(cls):
        cls.r.close()

    def decision(self, agent, payload):
        out = self.r.hook("guard", agent, payload).stdout.strip()
        if not out:
            return None
        d = json.loads(out)
        if agent == "gemini":
            return d.get("decision")
        if agent == "cursor":
            return d.get("permission")
        if agent == "puku":
            return d.get("decision")
        return (d.get("hookSpecificOutput") or {}).get("permissionDecision")

    def test_protected_files_are_denied_for_every_tool(self):
        log = str(self.r.dir / ".stratum/approvals.jsonl")
        self.assertEqual(self.decision("claude", {"tool_name": "Write", "tool_input": {"file_path": log}}), "deny")
        patch = "*** Begin Patch\n*** Update File: .stratum/approvals.jsonl\n@@\n+{}\n*** End Patch"
        self.assertEqual(self.decision("codex", {"tool_name": "apply_patch", "tool_input": {"command": patch}}), "deny")
        self.assertEqual(self.decision("commandcode", {"tool_name": "edit_file", "tool_display_name": "EDIT",
                                                       "tool_input": {"file_path": log}}), "deny")
        self.assertEqual(self.decision("gemini", {"tool_name": "write_file", "tool_input": {"file_path": log}}), "deny")
        self.assertEqual(self.decision("cursor", {"command": "echo {} >> .stratum/approvals.jsonl"}), "deny")
        self.assertEqual(self.decision("puku", {"tool_name": "FileWrite", "tool_input": {"file_path": log}}), "block")

    def test_human_only_commands_are_denied(self):
        for cmd in ("python3 .stratum/bin/stratum.py approve CON-0001", "py -3 .stratum\\bin\\stratum.py reject X-0001",
                    "stratum supersede ADR-0001 ADR-0002", 'gh pr comment 7 --body "/stratum approve WI-0002"',
                    "git commit -m wip --no-verify", "git config core.hooksPath /dev/null"):
            self.assertEqual(self.decision("claude", {"tool_name": "Bash", "tool_input": {"command": cmd}}), "deny", cmd)
        for cmd in ("cat .stratum/approvals.jsonl", "git log -p .stratum/approvals.jsonl", "python3 -m pytest",
                    "git commit -m 'add -n flag docs'"):
            self.assertIsNone(self.decision("claude", {"tool_name": "Bash", "tool_input": {"command": cmd}}), cmd)

    def test_governance_files_ask_or_deny(self):
        p = {"tool_name": "Edit", "tool_input": {"file_path": ".stratum/config.toml"}}
        self.assertEqual(self.decision("claude", p), "ask")
        self.assertEqual(self.decision("codex", p), "deny")
        self.assertIsNone(self.decision("claude", {"tool_name": "Edit", "tool_input": {"file_path": "src/app.py"}}))
        self.assertIsNone(self.decision("claude", {"tool_name": "Write", "tool_input": {"file_path": "/etc/hosts"}}))

    def test_hook_never_fails(self):
        for stdin in ("", "not json", "[1,2]"):
            r = self.r.cli("hook", "guard", "--agent", "claude", stdin=stdin)
            self.assertEqual(r.returncode, 0)
        r = run(self.r.dir, ENGINE, "--root", "/nonexistent", "hook", "session-start", stdin="", check=False)
        self.assertEqual(r.returncode, 0)

    def test_session_and_prompt_context(self):
        ctx = json.loads(self.r.hook("session-start", "claude", None).stdout)["hookSpecificOutput"]
        self.assertEqual(ctx["hookEventName"], "SessionStart")
        self.assertIn("Hard rules", ctx["additionalContext"])
        self.assertLess(len(ctx["additionalContext"]), 10000)
        hint = json.loads(self.r.hook("prompt", "claude", {"prompt": "login e bug, error dicche"}).stdout)
        self.assertIn("stratum-work", hint["hookSpecificOutput"]["additionalContext"])
        self.assertEqual(self.r.hook("prompt", "claude", {"prompt": "hello"}).stdout.strip(), "")

    @unittest.skipIf(not shutil.which("sh"), "needs sh")
    def test_hook_chain_fails_open(self):
        from importlib import util
        spec = util.spec_from_file_location("eng", self.r.dir / ENGINE)
        eng = util.module_from_spec(spec)
        spec.loader.exec_module(eng)
        cmd = eng.hook_command("/nonexistent/stratum.py", "hook guard --agent claude")
        r = subprocess.run(["sh", "-c", cmd], input="{}", capture_output=True, text=True)
        self.assertEqual(r.returncode, 0)


class ToolManagement(unittest.TestCase):
    def setUp(self):
        self.r = Repo("claude,cursor", markers=())

    def tearDown(self):
        self.r.close()

    def test_plugin_replaces_project_wiring_and_remove_cleans_up(self):
        out = self.r.cli("tools", "add", "claude-plugin").stdout
        self.assertIn("claude-plugin -> CLAUDE.md", out)
        d = self.r.dir
        self.assertFalse((d / ".claude/skills").exists())
        self.assertFalse((d / ".claude/settings.json").exists())
        self.assertIn("stratum:begin", (d / "CLAUDE.md").read_text(encoding="utf-8"))
        self.r.cli("tools", "remove", "cursor")
        self.assertFalse((d / ".cursor").exists())
        enabled = json.loads((d / ".stratum/adapters/enabled.json").read_text(encoding="utf-8"))["tools"]
        self.assertEqual(enabled, ["agents", "claude-plugin"])

    def test_custom_tool(self):
        self.r.cli("tools", "custom", "acme", "--instructions", "ACME.md", "--skills", ".acme/skills",
                   "--mcp-file", ".acme/mcp.json")
        d = self.r.dir
        self.assertIn("AGENTS.md", (d / "ACME.md").read_text(encoding="utf-8"))
        self.assertTrue((d / ".acme/skills/stratum-router/SKILL.md").exists())
        self.assertIn("stratum", json.loads((d / ".acme/mcp.json").read_text(encoding="utf-8"))["mcpServers"])
        self.assertIn("[adapters.custom.acme]", (d / ".stratum/config.toml").read_text(encoding="utf-8"))

    def test_unknown_tool_is_an_error(self):
        r = self.r.cli("tools", "add", "nosuchtool", check=False)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("unknown tool", r.stderr)


class Packages(unittest.TestCase):
    def test_packages_are_up_to_date(self):
        r = run(ROOT, "scripts/build_integrations.py", "--check", check=False)
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_manifests(self):
        cp = json.loads((ROOT / "integrations/plugin/.claude-plugin/plugin.json").read_text(encoding="utf-8"))
        self.assertEqual(cp["name"], "stratum")
        for a in cp["agents"]:
            self.assertTrue((ROOT / "integrations/plugin" / a).exists(), a)
        self.assertTrue((ROOT / "integrations/plugin" / cp["hooks"]).exists())
        ap = json.loads((ROOT / "integrations/plugin/plugin.json").read_text(encoding="utf-8"))
        self.assertEqual(ap["version"], cp["version"])
        ge = json.loads((ROOT / "integrations/gemini/gemini-extension.json").read_text(encoding="utf-8"))
        self.assertEqual(ge["version"], cp["version"])
        mk = json.loads((ROOT / ".claude-plugin/marketplace.json").read_text(encoding="utf-8"))
        self.assertTrue((ROOT / mk["plugins"][0]["source"]).is_dir())
        cx = json.loads((ROOT / ".agents/plugins/marketplace.json").read_text(encoding="utf-8"))
        self.assertTrue((ROOT / cx["plugins"][0]["source"]["path"]).is_dir())
        for pkg in ("plugin", "gemini"):
            nested = [p for p in (ROOT / "integrations" / pkg / "skills").rglob("SKILL.md")
                      if len(p.relative_to(ROOT / "integrations" / pkg / "skills").parts) != 2]
            self.assertEqual(nested, [], f"{pkg}: skills must be one level deep")

    def test_setup_skill_installs_from_its_bundle(self):
        skill = ROOT / "integrations/plugin/skills/stratum-setup"
        target = Path(tempfile.mkdtemp(prefix="stratum-setup-"))
        home = Path(tempfile.mkdtemp(prefix="stratum-home-"))
        try:
            out = run(ROOT, skill / "installer/install.py", target, "--dry-run", "--tools", "claude-plugin,codex").stdout
            self.assertIn("nothing was changed", out)
            self.assertFalse((target / ".stratum").exists())
            run(ROOT, skill / "installer/install.py", target, "--tools", "claude-plugin,codex")
            self.assertTrue((target / ".codex/hooks.json").exists())
            run(ROOT, skill / "installer/install.py", target, "--upgrade")
            run(ROOT, "install.py", "--global-skill", "--skill-dirs", str(home / "a"))
            self.assertTrue((home / "a/stratum-setup/installer/kit.zip").exists())
        finally:
            shutil.rmtree(target, ignore_errors=True)
            shutil.rmtree(home, ignore_errors=True)

    def test_shortly_example_builds_clean(self):
        out = Path(tempfile.mkdtemp(prefix="shortly-")) / "shortly"
        try:
            run(ROOT, "examples/shortly/build_example.py", out)
            lint = next((out / ".transcript").glob("*-lint.txt")).read_text(encoding="utf-8")
            self.assertIn("0 error(s), 0 warning(s)", lint)
            self.assertTrue((out / "docs/components/links-service/work").exists())
        finally:
            shutil.rmtree(out.parent, ignore_errors=True)

    def test_get_stratum_bootstrap_from_local_source(self):
        target = Path(tempfile.mkdtemp(prefix="stratum-get-"))
        try:
            run(ROOT, "get-stratum.py", "--source", ROOT, target, "--tools", "agents")
            self.assertTrue((target / ".stratum/bin/stratum.py").exists())
        finally:
            shutil.rmtree(target, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
