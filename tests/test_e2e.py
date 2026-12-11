"""
End-to-end tests for the Stratum CLI. Standard library only:

    python3 tests/test_e2e.py            (or: python3 -m unittest discover tests)

Human approvals are simulated in-process (the real command refuses to run without a TTY).
"""
import builtins
import contextlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
KIT = ROOT / "kit" / ".stratum"
sys.path.insert(0, str(KIT / "bin"))
import stratum  # noqa: E402


def sh(cwd, *args, check=True):
    r = subprocess.run(list(args), cwd=cwd, capture_output=True, text=True)
    if check and r.returncode != 0:
        raise AssertionError(f"{args} failed ({r.returncode}):\n{r.stdout}\n{r.stderr}")
    return r


class Repo:
    def __init__(self):
        self.dir = Path(tempfile.mkdtemp(prefix="stratum-test-"))
        sh(self.dir, "git", "init", "-q", "-b", "main")
        sh(self.dir, "git", "config", "user.email", "t@example.com")
        sh(self.dir, "git", "config", "user.name", "tester")
        shutil.copytree(KIT, self.dir / ".stratum")
        # These suites cover the core invariants on the 0.4 by-type layout; tests/test_v05.py covers the scoped one.
        cfg = self.dir / ".stratum" / "config.toml"
        cfg.write_text(cfg.read_text(encoding="utf-8").replace('mode = "scoped"', 'mode = "by-type"', 1), encoding="utf-8")

    def cli(self, *args, check=True, env=None):
        e = dict(os.environ)
        e.update(env or {})
        r = subprocess.run([sys.executable, str(self.dir / ".stratum/bin/stratum.py"), *args],
                           cwd=self.dir, capture_output=True, text=True, env=e)
        if check and r.returncode != 0:
            raise AssertionError(f"stratum {' '.join(args)} -> {r.returncode}\n{r.stdout}\n{r.stderr}")
        return r

    def new(self, *args):
        out = self.cli("new", *args).stdout
        m = re.search(r"^(\S+) created: (\S+)", out, re.M)
        return m.group(1), self.dir / m.group(2)

    def fill(self, path, **fields):
        text = path.read_text(encoding="utf-8")
        text = re.sub(r"\{\{[^}]*\}\}", "Filled for the test.", text)
        for k, v in fields.items():
            text = stratum.set_fm_field(text, k, v)
        path.write_text(text, encoding="utf-8")

    def set(self, path, **fields):
        text = path.read_text(encoding="utf-8")
        for k, v in fields.items():
            text = stratum.set_fm_field(text, k, v)
        path.write_text(text, encoding="utf-8")

    def approve(self, *ids, packet=False):
        """Simulate a human at an interactive terminal."""
        orig_req, orig_input = stratum.require_human, builtins.input
        stratum.require_human = lambda action: None
        builtins.input = lambda prompt="": ids[0]
        try:
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
                args = ["--root", str(self.dir), "approve", *ids] + (["--packet"] if packet else [])
                code = stratum.main(args)
            return code, buf.getvalue()
        finally:
            stratum.require_human, builtins.input = orig_req, orig_input

    def lint_codes(self):
        r = self.cli("lint", "--json", check=False)
        return [i["code"] for i in json.loads(r.stdout) if i["level"] == "error"], json.loads(r.stdout)

    def write(self, rel, text):
        p = self.dir / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")

    def cleanup(self):
        shutil.rmtree(self.dir, ignore_errors=True)


class EndToEnd(unittest.TestCase):
    def setUp(self):
        self.r = Repo()
        self.r.cli("init", "--tools", "all", "--hooks", "--ci", "github")

    def tearDown(self):
        self.r.cleanup()

    def build_spine(self):
        r = self.r
        con = next((r.dir / "docs/00-governance").glob("CON-0001*.md"))
        r.fill(con, status="proposed")
        self.assertEqual(r.approve("CON-0001")[0], 0)
        vis, p = r.new("vision", "Commerce platform")
        r.fill(p, status="proposed")
        goal, pg = r.new("goal", "Fast checkout", "--traces", vis, "--priority", "must")
        r.fill(pg, status="proposed")
        cap, pc = r.new("capability", "Checkout", "--traces", goal, "--priority", "must")
        r.fill(pc, status="proposed")
        fr, pf = r.new("requirement", "Pay with saved card", "--traces", cap, "--priority", "must")
        r.fill(pf, status="proposed")
        nfr, pn = r.new("nfr", "Checkout latency", "--kind", "performance", "--traces", cap, "--priority", "must")
        r.fill(pn, status="proposed")
        adr, pa = r.new("adr", "Modular monolith first", "--traces", f"{fr},{nfr}")
        r.fill(pa, status="proposed")
        svc, ps = r.new("service", "Checkout service", "--traces", f"{cap},{adr}")
        r.fill(ps, status="proposed", code_paths=["services/checkout/**"])
        code, out = r.approve(vis, goal, cap, fr, nfr, adr, svc)
        self.assertEqual(code, 0, out)
        return dict(vis=vis, goal=goal, cap=cap, fr=fr, nfr=nfr, adr=adr, svc=svc, fr_path=pf, svc_path=ps)

    def test_full_workflow(self):
        r = self.r
        ids = self.build_spine()
        errors, _ = r.lint_codes()
        self.assertEqual(errors, [], errors)

        # Approved means frozen: an edit makes the approval stale.
        original = ids["fr_path"].read_text(encoding="utf-8")
        ids["fr_path"].write_text(original + "\nSneaky edit.\n", encoding="utf-8")
        self.assertIn("APPROVAL_STALE", r.lint_codes()[0])
        ids["fr_path"].write_text(original, encoding="utf-8")

        # An agent cannot approve by editing the status.
        q_id, qp = r.new("requirement", "Agent-approved FR", "--traces", ids["cap"], "--priority", "should")
        r.fill(qp, status="approved")
        self.assertIn("APPROVAL_MISSING", r.lint_codes()[0])
        r.set(qp, status="draft")

        # The approve command itself refuses without a TTY.
        res = r.cli("approve", q_id, check=False)
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("human-only", res.stderr)

        # Base commit with some code and a package manifest.
        r.write("services/checkout/app.py", "print('checkout')\n")
        r.write("package.json", json.dumps({"dependencies": {"lodash": "4.17.20"}}))
        r.cli("status")
        sh(r.dir, "git", "add", "-A")
        sh(r.dir, "git", "commit", "-qm", "base")

        # Bugfix work item from a prompt, approved as a packet.
        wi, pw = r.new("work", "Fix 500 on checkout", "--kind", "bugfix", "--traces", ids["svc"],
                       "--request", "checkout page e 500 error ashche")
        r.fill(pw, status="proposed", scope=["services/checkout/**"])
        self.assertIn("checkout page e 500 error ashche", pw.read_text(encoding="utf-8"))
        code, out = r.approve(wi, packet=True)
        self.assertEqual(code, 0, out)
        branch = r.cli("pr", "branch", wi).stdout.strip()
        self.assertTrue(branch.startswith(f"bugfix/{wi}-"), branch)
        sh(r.dir, "git", "checkout", "-qb", branch)

        # in-progress without a spec validation is an error.
        r.set(pw, status="in-progress")
        self.assertIn("SPEC_VALIDATION", r.lint_codes()[0])
        r.set(pw, status="approved")
        out = r.cli("validation", wi, "--kind", "spec", "--validator", "validator-agent").stdout
        vpath = r.dir / re.search(r"created: (\S+)", out).group(1)
        r.set(vpath, verdict="pass", status="final")
        r.set(pw, status="in-progress", assignee="implementer-agent")
        self.assertEqual(r.lint_codes()[0], [])

        # Scope: in-scope change passes, out-of-scope change fails.
        r.write("services/checkout/app.py", "print('fixed')\n")
        self.assertEqual(r.cli("scope", wi, "--base", "main", check=False).returncode, 0)
        r.write("services/billing/x.py", "x = 1\n")
        res = r.cli("scope", wi, "--base", "main", check=False)
        self.assertEqual(res.returncode, 1)
        self.assertIn("services/billing/x.py", res.stdout)
        (r.dir / "services/billing/x.py").unlink()

        # Dependency governance: undeclared change fails, declared passes.
        r.write("package.json", json.dumps({"dependencies": {"lodash": "4.17.21", "axios": "1.7.0"}}))
        res = r.cli("deps", "check", "--item", wi, "--base", "main", check=False)
        self.assertEqual(res.returncode, 1, res.stdout)
        self.assertIn("UNDECLARED", res.stdout)
        dep, pd = r.new("work", "Upgrade lodash, add axios", "--kind", "dependency", "--traces", ids["svc"])
        r.fill(pd, status="proposed", packages=["lodash@4.17.21", "axios@1.7.0"], major=False,
               scope=["package.json", "package-lock.json"])
        self.assertEqual(r.approve(dep)[0], 0)
        res = r.cli("deps", "check", "--item", dep, "--base", "main", check=False)
        self.assertEqual(res.returncode, 0, res.stdout)

        # Code validation by someone else -> done.
        r.set(pw, status="in-review")
        out = r.cli("validation", wi, "--kind", "code", "--validator", "validator-agent").stdout
        cpath = r.dir / re.search(r"created: (\S+)", out).group(1)
        self.assertIn("regression test", cpath.read_text(encoding="utf-8"))
        r.set(cpath, verdict="pass", status="final")
        r.set(pw, status="done")
        self.assertNotIn("CODE_VALIDATION", r.lint_codes()[0])

        # Independence: validator == assignee is an error.
        r.set(cpath, validator="implementer-agent")
        self.assertIn("VALIDATOR_NOT_INDEPENDENT", r.lint_codes()[0])
        r.set(cpath, validator="validator-agent")

        # PR body, owner, scan, status.
        body = r.cli("pr", "body", wi, "--base", "main").stdout
        for needle in ("[bugfix]", "Reproduction", "Root cause", "Validation", "Scope check", "Dependency changes"):
            self.assertIn(needle, body)
        own = r.cli("owner", "services/checkout/app.py").stdout
        self.assertIn(ids["svc"], own)
        self.assertIn("not mapped", r.cli("owner", "legacy/thing.py").stdout)
        r.cli("scan")
        self.assertTrue((r.dir / ".stratum/memory/inventory.md").exists())
        r.cli("status")
        status = (r.dir / "STATUS.md").read_text(encoding="utf-8")
        for needle in ("Adoption coverage", "Work items by kind", "| bugfix |", "Recent human decisions"):
            self.assertIn(needle, status)

        # Trace from the work item back to the vision.
        trace = r.cli("trace", wi).stdout
        self.assertIn(ids["vis"], trace)

    def test_hotfix_postmortem_overdue(self):
        r = self.r
        ids = self.build_spine()
        hf, ph = r.new("work", "Payments down", "--kind", "hotfix", "--traces", ids["svc"])
        r.fill(ph, status="proposed", scope=["services/checkout/**"], postmortem_due="2020-01-01")
        self.assertEqual(r.approve(hf)[0], 0)
        out = r.cli("validation", hf, "--kind", "spec", "--validator", "v").stdout
        r.set(r.dir / re.search(r"created: (\S+)", out).group(1), verdict="pass", status="final")
        r.set(ph, status="in-review")
        self.assertIn("POSTMORTEM_OVERDUE", r.lint_codes()[0])
        pm, pp = r.new("analysis", "Payments outage", "--kind", "postmortem", "--traces", hf)
        r.fill(pp, status="proposed")
        self.assertEqual(r.approve(pm)[0], 0)
        self.assertNotIn("POSTMORTEM_OVERDUE", r.lint_codes()[0])

    def test_pr_channel_and_approvers(self):
        r = self.r
        ids = self.build_spine()
        adr2, pa = r.new("adr", "Use PostgreSQL", "--traces", ids["fr"])
        r.fill(pa, status="proposed")
        cfg = r.dir / ".stratum/config.toml"
        cfg.write_text(cfg.read_text(encoding="utf-8").replace('# adr = ["architect-login", "cto-login"]',
                                                                'adr = ["bob"]'), encoding="utf-8")
        env = {"GITHUB_ACTIONS": "true"}
        res = r.cli("approve", adr2, "--channel", "pr", "--by", "alice", check=False, env=env)
        self.assertEqual(res.returncode, 1)
        self.assertIn("not an approver", res.stderr)
        r.cli("approve", adr2, "--channel", "pr", "--by", "bob", env=env)
        log = (r.dir / ".stratum/approvals.jsonl").read_text(encoding="utf-8").splitlines()
        self.assertEqual(json.loads(log[-1])["channel"], "pr")
        self.assertEqual(r.lint_codes()[0], [])
        # Outside CI the PR channel refuses.
        self.assertNotEqual(r.cli("approve", adr2, "--channel", "pr", "--by", "bob", check=False,
                                  env={"GITHUB_ACTIONS": ""}).returncode, 0)

    def test_ci_modes_and_append_only_log(self):
        r = self.r
        con = next((r.dir / "docs/00-governance").glob("CON-0001*.md"))
        r.set(con, status="approved")  # agent-style forgery
        self.assertEqual(r.cli("lint", "--ci", check=False).returncode, 0)  # warn mode
        cfg = r.dir / ".stratum/config.toml"
        cfg.write_text(cfg.read_text(encoding="utf-8").replace('mode = "warn"', 'mode = "enforce"'), encoding="utf-8")
        self.assertEqual(r.cli("lint", "--ci", check=False).returncode, 1)
        r.set(con, status="draft")
        r.fill(con, status="proposed")
        self.assertEqual(r.approve("CON-0001")[0], 0)
        sh(r.dir, "git", "add", "-A")
        sh(r.dir, "git", "commit", "-qm", "approved")
        log = r.dir / ".stratum/approvals.jsonl"
        log.write_text(log.read_text(encoding="utf-8").replace("tester", "someone-else"), encoding="utf-8")
        codes, _ = r.lint_codes()
        res = r.cli("lint", "--base", "HEAD", check=False)
        self.assertIn("APPROVAL_LOG_REWRITTEN", res.stdout)

    def test_route_infers_intent_without_commands(self):
        r = self.r
        cases = {
            "checkout page e 500 error ashche, kaj korche na": "work:bugfix",
            "lodash upgrade koro, version update lagbe": "work:dependency",
            "order service ta slow hocche, optimize koro": "work:performance",
            "postgres vs mongodb konta valo amader jonno?": "decision",
            "আমাদের প্রোডাক্টের ভিশন কি হবে, কাদের জন্য বানাব?": "vision",
            "production down, customers affected, urgent": "work:hotfix",
            "thik ache approve": "approval",
            "project ki obostha, next ki?": "status",
        }
        for msg, intent in cases.items():
            out = json.loads(r.cli("route", msg, "--json").stdout)
            self.assertTrue(out["intents"], msg)
            self.assertEqual(out["intents"][0]["intent"], intent, msg)
        self.assertEqual(json.loads(r.cli("route", "hello there", "--json").stdout)["confidence"], "none")

    def test_installer_fresh_and_upgrade(self):
        target = Path(tempfile.mkdtemp(prefix="stratum-install-"))
        try:
            (target / "AGENTS.md").write_text("# Existing agent notes\nKeep me.\n", encoding="utf-8")
            sh(ROOT, sys.executable, "install.py", str(target), "--tools", "all")
            agents = (target / "AGENTS.md").read_text(encoding="utf-8")
            self.assertIn("Keep me.", agents)
            self.assertIn("stratum:begin", agents)
            for p in (".agents/skills/stratum-work/SKILL.md", ".claude/skills/stratum-router/SKILL.md",
                      ".claude/agents/stratum-validator.md", "CLAUDE.md", ".gemini/settings.json", "STATUS.md",
                      ".codex/agents/stratum-validator.toml", ".commandcode/agents/stratum-validator.md"):
                self.assertTrue((target / p).exists(), p)
            mem = target / ".stratum/memory/working.md"
            mem.write_text("my notes", encoding="utf-8")
            sh(ROOT, sys.executable, "install.py", str(target), "--upgrade")
            self.assertEqual(mem.read_text(encoding="utf-8"), "my notes")
            self.assertNotEqual(sh(ROOT, sys.executable, "install.py", str(target), check=False).returncode, 0)
        finally:
            shutil.rmtree(target, ignore_errors=True)

    def test_mini_toml_matches_tomllib(self):
        try:
            import tomllib
        except ImportError:
            self.skipTest("tomllib not available (Python < 3.11)")
        text = (KIT / "config.toml").read_text(encoding="utf-8")
        self.assertEqual(stratum.mini_toml(text), tomllib.loads(text))

    def test_every_work_kind_has_a_template_with_its_sections(self):
        for kind, spec in stratum.DEFAULT_WORK_KINDS.items():
            tpl = KIT / "templates" / f"work-{kind}.md"
            self.assertTrue(tpl.exists(), tpl)
            secs = stratum.parse_sections(tpl.read_text(encoding="utf-8"))
            for name in ["Request"] + spec["sections"]:
                self.assertNotEqual(stratum.section_status(secs, name), "missing", f"{kind}: {name}")

    def test_templates_have_required_sections(self):
        for (t, k), extra in stratum.KIND_SECTIONS.items():
            tpl = KIT / "templates" / f"{t}-{k}.md"
            secs = stratum.parse_sections(tpl.read_text(encoding="utf-8"))
            for name in stratum.REQUIRED_SECTIONS[t] + extra:
                self.assertNotEqual(stratum.section_status(secs, name), "missing", f"{tpl.name}: {name}")
        for t, req in stratum.REQUIRED_SECTIONS.items():
            if t in ("work", "validation"):
                continue
            tpl = KIT / "templates" / f"{t}.md"
            secs = stratum.parse_sections(tpl.read_text(encoding="utf-8"))
            for name in req:
                self.assertNotEqual(stratum.section_status(secs, name), "missing", f"{tpl.name}: {name}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
