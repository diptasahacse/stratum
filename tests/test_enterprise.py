"""
Enterprise-scale tests: namespaces, renumbering, config inheritance and locked policy, approval rules/quorum/
separation of duties/RFC periods, agent status transitions, search, hierarchical index, federation (registry,
cross-repo traces, graph, impact), contracts, tech radar, fitness functions, SLO budget freeze, initiatives,
audit, metrics, MCP server and performance.

    python3 tests/test_enterprise.py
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
import time
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_e2e import KIT, Repo, sh, stratum  # noqa: E402


def approve_as(repo, by, *ids, packet=False, expect=0):
    orig_req, orig_input = stratum.require_human, builtins.input
    stratum.require_human = lambda action: None
    builtins.input = lambda prompt="": ids[0]
    try:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
            code = stratum.main(["--root", str(repo.dir), "approve", *ids, "--by", by] + (["--packet"] if packet else []))
        out = buf.getvalue()
        if expect is not None:
            assert code == expect, f"approve {ids} by {by} -> {code}\n{out}"
        return code, out
    finally:
        stratum.require_human, builtins.input = orig_req, orig_input


def config_append(repo, text):
    cfg = repo.dir / ".stratum/config.toml"
    cfg.write_text(cfg.read_text(encoding="utf-8") + "\n" + text + "\n", encoding="utf-8")


def config_set(repo, table, key, value):
    """Set `key = value` (a TOML literal) inside [table] of the repository config."""
    cfg = repo.dir / ".stratum/config.toml"
    lines = cfg.read_text(encoding="utf-8").splitlines()
    try:
        start = lines.index(f"[{table}]")
    except ValueError:
        lines += ["", f"[{table}]", f"{key} = {value}"]
        cfg.write_text("\n".join(lines) + "\n", encoding="utf-8")
        return
    end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("[")), len(lines))
    for i in range(start + 1, end):
        if re.match(rf"^{re.escape(key)}\s*=", lines[i]):
            lines[i] = f"{key} = {value}"
            break
    else:
        lines.insert(start + 1, f"{key} = {value}")
    cfg.write_text("\n".join(lines) + "\n", encoding="utf-8")


def spine(repo, ns=""):
    """Constitution, vision, goal, capability, FR, NFR, ADR, service - all approved."""
    con = next((repo.dir / "docs/00-governance").glob("*CON-0001*.md"))
    repo.fill(con, status="proposed")
    approve_as(repo, "tester", con.name.split("-project")[0])
    ids = {}
    for key, args, extra in [
        ("vis", ("vision", "Platform"), {}),
        ("goal", ("goal", "Fast checkout", "--traces", "{vis}", "--priority", "must"), {}),
        ("cap", ("capability", "Checkout", "--traces", "{goal}", "--priority", "must"), {}),
        ("fr", ("requirement", "Pay", "--traces", "{cap}", "--priority", "must"), {}),
        ("nfr", ("nfr", "Latency", "--kind", "performance", "--traces", "{cap}"), {}),
        ("adr", ("adr", "Monolith first", "--traces", "{fr},{nfr}"), {}),
        ("svc", ("service", "Checkout service", "--traces", "{cap},{adr}"),
         {"code_paths": ["services/checkout/**"], "provides": ["api:checkout-v1"], "domain": "commerce",
          "contracts": ["services/checkout/openapi.json"]}),
    ]:
        args = [x.format(**ids) for x in args]
        did, path = repo.new(*args)
        repo.fill(path, status="proposed", **extra)
        ids[key], ids[key + "_path"] = did, path
    approve_as(repo, "tester", *[ids[k] for k in ("vis", "goal", "cap", "fr", "nfr", "adr", "svc")])
    return ids


class Enterprise(unittest.TestCase):
    def setUp(self):
        self.tmp = []

    def tearDown(self):
        for r in self.tmp:
            r.cleanup()

    def repo(self, ns=""):
        r = Repo()
        self.tmp.append(r)
        if ns:
            config_append(r, "")
            cfg = r.dir / ".stratum/config.toml"
            cfg.write_text(cfg.read_text(encoding="utf-8").replace('namespace = ""', f'namespace = "{ns}"'),
                           encoding="utf-8")
        r.cli("init", "--tools", "agents")
        return r

    # ------------------------------------------------------------------ scale foundations
    def test_namespace_and_renumber_duplicates(self):
        r = self.repo("PAY")
        config_set(r, "project", "require_namespace", "true")
        ids = spine(r)
        self.assertTrue(ids["vis"].startswith("PAY-VIS-"))
        self.assertEqual(r.lint_codes()[0], [])
        sh(r.dir, "git", "add", "-A")
        sh(r.dir, "git", "commit", "-qm", "base")
        sh(r.dir, "git", "checkout", "-qb", "feature")
        fr2, p2 = r.new("requirement", "Branch FR", "--traces", ids["cap"])
        # simulate a parallel branch that already used the same ID on main
        dup = r.dir / "docs/20-analysis/requirements" / p2.name.replace("branch-fr", "other")
        sh(r.dir, "git", "stash", "-u", "-q")
        sh(r.dir, "git", "checkout", "-q", "main")
        r.new("requirement", "Other", "--traces", ids["cap"])
        sh(r.dir, "git", "add", "-A")
        sh(r.dir, "git", "commit", "-qm", "other")
        sh(r.dir, "git", "checkout", "-q", "feature")
        sh(r.dir, "git", "stash", "pop", "-q")
        sh(r.dir, "git", "merge", "-q", "main", "-m", "merge")
        self.assertIn("DUPLICATE_ID", r.lint_codes()[0])
        out = r.cli("renumber", "--fix-duplicates", "--base", "main").stdout
        self.assertIn("->", out)
        self.assertNotIn("DUPLICATE_ID", r.lint_codes()[0])
        # IDs without namespace are rejected
        bad = r.dir / "docs/20-analysis/requirements/FR-0099-x.md"
        bad.write_text(p2.read_text(encoding="utf-8").replace(fr2, "FR-0099").replace(
            "PAY-FR-", "FR-"), encoding="utf-8") if p2.exists() else None
        if bad.exists():
            self.assertIn("NAMESPACE_REQUIRED", r.lint_codes()[0])

    def test_config_extends_and_locked_policy(self):
        r = self.repo()
        org = r.dir / "org.toml"
        org.write_text('[policy]\nlocked = ["ci.mode"]\n[ci]\nmode = "enforce"\n[nfr]\nrequired_categories = ["performance"]\n',
                       encoding="utf-8")
        cfg = r.dir / ".stratum/config.toml"
        cfg.write_text('extends = ["org.toml"]\n' + cfg.read_text(encoding="utf-8"), encoding="utf-8")
        p = stratum.Project(r.dir)
        self.assertEqual(p.cfg["nfr"]["required_categories"], ["performance", "scalability", "availability", "reliability",
                                                                "security", "privacy", "observability", "maintainability",
                                                                "cost", "compliance"])  # local file overrides
        self.assertIn("POLICY_OVERRIDE", r.lint_codes()[0])  # local sets ci.mode = "warn"
        cfg.write_text(cfg.read_text(encoding="utf-8").replace('mode = "warn"', 'mode = "enforce"'), encoding="utf-8")
        self.assertNotIn("POLICY_OVERRIDE", r.lint_codes()[0])

    def test_search_and_hierarchical_index(self):
        r = self.repo()
        ids = spine(r)
        out = json.loads(r.cli("search", "checkout service", "--json").stdout)
        self.assertEqual(out[0]["id"], ids["svc"])
        config_set(r, "index", "max_rows", "3")
        r.cli("index")
        self.assertTrue((r.dir / ".stratum/memory/index/commerce.md").exists())
        self.assertIn("## Domains", (r.dir / ".stratum/memory/index.md").read_text(encoding="utf-8"))

    def test_performance_on_many_documents(self):
        r = self.repo()
        ids = spine(r)
        cap = ids["cap"]
        tpl = ids["fr_path"].read_text(encoding="utf-8")
        d = r.dir / "docs/20-analysis/requirements"
        for i in range(100, 3100):
            fid = f"FR-{i:04d}"
            d.joinpath(f"{fid}-gen.md").write_text(
                stratum.set_fm_field(stratum.set_fm_field(tpl, "id", fid), "status", "draft"), encoding="utf-8")
        t0 = time.time()
        r.cli("lint", check=False)
        r.cli("status")
        elapsed = time.time() - t0
        self.assertLess(elapsed, 60, f"lint+status on 3000+ docs took {elapsed:.1f}s")

    # ------------------------------------------------------------------ governance
    def test_quorum_groups_separation_of_duties_and_rfc(self):
        r = self.repo()
        ids = spine(r)
        config_append(r, '[approval.groups]\narb = ["alice", "bob", "carol"]\n')
        cfg = r.dir / ".stratum/config.toml"
        cfg.write_text(cfg.read_text(encoding="utf-8").replace(
            'channels = ["terminal", "pr"]',
            'channels = ["terminal", "pr"]\nseparation_of_duties = true\n'
            'rules = [ { match = { type = "adr", level = "enterprise" }, groups = ["arb"], quorum = 2, min_proposed_days = 0 } ]'),
            encoding="utf-8")
        adr, pa = r.new("adr", "Event bus for the org", "--traces", ids["fr"])
        r.fill(pa, level="enterprise", author="alice")
        r.cli("propose", adr)
        self.assertIn("proposed_at", pa.read_text(encoding="utf-8"))
        approve_as(r, "dave", adr, expect=1)        # not in group
        approve_as(r, "alice", adr, expect=1)       # author: separation of duties
        approve_as(r, "bob", adr)                   # 1/2
        self.assertIn("status: proposed", pa.read_text(encoding="utf-8"))
        approve_as(r, "bob", adr, expect=1)         # same person twice
        approve_as(r, "carol", adr)                 # 2/2 -> approved
        self.assertIn("status: approved", pa.read_text(encoding="utf-8"))
        self.assertEqual(r.lint_codes()[0], [])
        # RFC period
        cfg.write_text(cfg.read_text(encoding="utf-8").replace("min_proposed_days = 0", "min_proposed_days = 7"), encoding="utf-8")
        adr2, pb = r.new("adr", "Second org decision", "--traces", ids["fr"])
        r.fill(pb, level="enterprise", author="alice")
        r.cli("propose", adr2)
        code, out = approve_as(r, "bob", adr2, expect=1)
        self.assertIn("comment period", out)

    def test_mark_transitions_are_checked(self):
        r = self.repo()
        ids = spine(r)
        wi, pw = r.new("work", "Fix bug", "--kind", "bugfix", "--traces", ids["svc"])
        r.fill(pw, scope=["services/checkout/**"])
        res = r.cli("mark", wi, "in-progress", check=False)
        self.assertNotEqual(res.returncode, 0)
        self.assertNotEqual(r.cli("mark", wi, "approved", check=False).returncode, 0)
        r.cli("propose", wi)
        approve_as(r, "tester", wi)
        self.assertIn("spec validation", r.cli("mark", wi, "in-progress", check=False).stderr)
        out = r.cli("validation", wi, "--kind", "spec", "--validator", "v").stdout
        r.set(r.dir / re.search(r"created: (\S+)", out).group(1), verdict="pass", status="final")
        r.cli("mark", wi, "in-progress", "--assignee", "impl")
        self.assertIn("started_at", pw.read_text(encoding="utf-8"))
        r.cli("mark", wi, "in-review")
        self.assertIn("code validation", r.cli("mark", wi, "done", check=False).stderr)

    def test_tech_radar_and_fitness(self):
        r = self.repo()
        ids = spine(r)
        (r.dir / ".stratum/tech-radar.toml").write_text('[npm]\nmoment = "hold"\nreact = "adopt"\n', encoding="utf-8")
        r.write("package.json", json.dumps({"dependencies": {"react": "19.0.0"}}))
        sh(r.dir, "git", "add", "-A")
        sh(r.dir, "git", "commit", "-qm", "base")
        dep, pd = r.new("work", "Add moment", "--kind", "dependency", "--traces", ids["svc"])
        r.fill(pd, status="proposed", packages=["moment@2.30.0"], major=False, scope=["package.json"])
        approve_as(r, "tester", dep)
        r.write("package.json", json.dumps({"dependencies": {"react": "19.0.0", "moment": "2.30.0"}}))
        res = r.cli("deps", "check", "--item", dep, "--base", "HEAD", check=False)
        self.assertIn("RADAR_HOLD", res.stdout)
        self.assertEqual(res.returncode, 1)
        config_set(r, "fitness", "checks", '[ { id = "ok-check", adr = "%s", run = "exit 0" }, '
                   '{ id = "bad-check", adr = "%s", run = "echo layering violation; exit 3" } ]' % (ids["adr"], ids["adr"]))
        res = r.cli("fitness", "run", check=False)
        self.assertEqual(res.returncode, 1)
        self.assertIn("layering violation", res.stdout)
        self.assertEqual(r.cli("fitness", "run", "--id", "ok-check").returncode, 0)
        r.cli("status")
        self.assertIn("Fitness functions", (r.dir / "STATUS.md").read_text(encoding="utf-8"))

    # ------------------------------------------------------------------ federation
    def test_registry_cross_repo_traces_graph_impact_initiative(self):
        reg = self.repo("ORG")
        reg.cli("registry", "init")
        self.assertTrue((reg.dir / "config/org.toml").exists())
        org = spine(reg)
        init, pi = reg.new("initiative", "Checkout v2 everywhere", "--traces", org["goal"])
        reg.fill(pi, children=["PAY-WI-0001", "CAT-WI-0001"], repos=["payments", "catalog"])
        repos = {}
        for ns, provides, consumes in (("PAY", ["api:payments-v1"], ["api:catalog-v2"]),
                                       ("CAT", ["api:catalog-v2"], [])):
            r = self.repo(ns)
            config_set(r, "federation", "registry_path", f'"{reg.dir.as_posix()}"')
            config_set(r, "federation", "repo", f'"{ns.lower()}"')
            ids = spine(r)
            r.set(ids["svc_path"], provides=provides, consumes=consumes)
            approve_as(r, "tester2", ids["svc"])
            wi, pw = r.new("work", "Adopt checkout v2", "--kind", "improvement", "--traces", f"{ids['svc']}")
            r.fill(pw, scope=["services/**"])
            r.set(pw, traces=[ids["svc"], init])
            repos[ns] = (r, ids, wi)
            r.cli("publish", "--to-registry")
        out = reg.cli("registry", "build").stdout
        self.assertIn("services", out)
        data = json.loads((reg.dir / "registry.json").read_text(encoding="utf-8"))
        self.assertEqual(data["apis"]["api:catalog-v2"]["consumers"], ["PAY-SVC-0001"])
        self.assertTrue((reg.dir / "CATALOG.md").exists())
        pay, pay_ids, pay_wi = repos["PAY"]
        codes, issues = pay.lint_codes()
        self.assertNotIn("TRACE_UNKNOWN", codes, issues)  # ORG-INIT-0001 resolves through the registry
        g = pay.cli("graph", pay_ids["svc"]).stdout
        self.assertIn("CAT-SVC-0001", g)
        cat, cat_ids, _ = repos["CAT"]
        imp = cat.cli("impact", cat_ids["svc"]).stdout
        self.assertIn("PAY-SVC-0001", imp)
        st = reg.cli("initiative", "status", init).stdout
        self.assertIn("PAY-WI-0001", st)
        self.assertIn("draft", st)
        bs = pay.cli("catalog", "export").stdout
        self.assertIn("kind: Component", bs)
        self.assertIn("providesApis", bs)

    def test_contract_breaking_change_needs_cr(self):
        r = self.repo()
        ids = spine(r)
        spec = {"openapi": "3.0.0", "paths": {"/checkouts": {"post": {"responses": {"201": {}}}},
                                              "/checkouts/{id}": {"get": {"responses": {"200": {}}}}}}
        r.write("services/checkout/openapi.json", json.dumps(spec))
        sh(r.dir, "git", "add", "-A")
        sh(r.dir, "git", "commit", "-qm", "base")
        del spec["paths"]["/checkouts/{id}"]
        r.write("services/checkout/openapi.json", json.dumps(spec))
        wi, pw = r.new("work", "Drop GET", "--kind", "improvement", "--traces", ids["svc"])
        r.fill(pw, scope=["services/checkout/**"])
        res = r.cli("contracts", "check", "--base", "HEAD", "--item", wi, check=False)
        self.assertEqual(res.returncode, 1, res.stdout)
        self.assertIn("removed path /checkouts/{id}", res.stdout)
        cr, pc = r.new("change", "Remove GET checkout", "--affects", ids["svc"], "--traces", ids["fr"])
        r.fill(pc, status="proposed")
        approve_as(r, "tester", cr)
        r.set(pw, breaking_change=True, traces=[ids["svc"], cr])
        res = r.cli("contracts", "check", "--base", "HEAD", "--item", wi, check=False)
        self.assertEqual(res.returncode, 0, res.stdout)

    # ------------------------------------------------------------------ operations
    def test_slo_budget_freeze_audit_metrics(self):
        r = self.repo()
        ids = spine(r)
        slo, ps = r.new("slo", "Checkout availability", "--traces", f"{ids['nfr']},{ids['svc']}")
        r.fill(ps, status="proposed", objective=99.95, sla=99.9)
        approve_as(r, "tester", slo)
        feat, pf = r.new("work", "New checkout button", "--kind", "feature", "--traces", ids["fr"])
        r.fill(pf, scope=["services/checkout/**"])
        r.set(pf, traces=[ids["fr"], ids["svc"]])
        actuals = r.dir / "actuals.json"
        actuals.write_text(json.dumps([{"slo": slo, "actual": 99.81, "budget_remaining": -0.2}]), encoding="utf-8")
        out = r.cli("slo", "import", str(actuals)).stdout
        self.assertIn("frozen", out)
        res = r.cli("propose", feat, check=False)
        self.assertEqual(res.returncode, 1)
        self.assertIn("frozen", res.stderr)
        self.assertIn("BUDGET_FREEZE", [i["code"] for i in r.lint_codes()[1]])
        self.assertIn("Reliability (actuals)", (r.dir / "STATUS.md").read_text(encoding="utf-8"))
        audit = r.cli("audit", "export").stdout
        self.assertIn(ids["svc"], audit)
        self.assertIn("Still valid", audit)
        m = json.loads(r.cli("metrics", "--json").stdout)
        self.assertIn("code_first_pass", m)

    def test_mcp_server(self):
        r = self.repo()
        spine(r)
        msgs = [{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18"}},
                {"jsonrpc": "2.0", "method": "notifications/initialized"},
                {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
                {"jsonrpc": "2.0", "id": 3, "method": "tools/call",
                 "params": {"name": "stratum_route", "arguments": {"message": "checkout e 500 error ashche"}}},
                {"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "stratum_approve", "arguments": {}}}]
        p = subprocess.run([sys.executable, str(r.dir / ".stratum/bin/stratum.py"), "mcp"], cwd=r.dir,
                           input="\n".join(json.dumps(m) for m in msgs) + "\n", capture_output=True, text=True, timeout=60)
        replies = [json.loads(x) for x in p.stdout.splitlines() if x.strip()]
        self.assertEqual([x["id"] for x in replies], [1, 2, 3, 4])
        self.assertEqual(replies[0]["result"]["serverInfo"]["name"], "stratum")
        names = {t["name"] for t in replies[1]["result"]["tools"]}
        self.assertIn("stratum_route", names)
        self.assertNotIn("stratum_approve", names)
        self.assertIn("work:bugfix", replies[2]["result"]["content"][0]["text"])
        self.assertIn("error", replies[3])


if __name__ == "__main__":
    unittest.main(verbosity=2)
