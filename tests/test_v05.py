"""Stratum 0.5: scoped layout, lifecycle types, shaping and test-first rounds.

    python3 -m unittest tests.test_v05
"""
import re
import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_e2e import Repo, sh  # noqa: E402


class Scoped(unittest.TestCase):
    def setUp(self):
        self.r = Repo()
        cfg = self.r.dir / ".stratum/config.toml"
        cfg.write_text(cfg.read_text(encoding="utf-8").replace('mode = "by-type"', 'mode = "scoped"', 1),
                       encoding="utf-8")
        self.r.cli("init", "--tools", "agents")

    def tearDown(self):
        self.r.cleanup()

    def rel(self, path):
        return path.relative_to(self.r.dir).as_posix()

    def spine(self):
        r = self.r
        con = next((r.dir / "docs/governance").glob("CON-0001*.md"))
        r.fill(con, status="proposed")
        self.assertEqual(r.approve("CON-0001")[0], 0)
        vis, pv = r.new("vision", "ShopNow", "--horizon", "now")
        goal, pg = r.new("goal", "Fast checkout", "--traces", vis, "--horizon", "now")
        cap, pc = r.new("capability", "Checkout", "--traces", goal, "--horizon", "now")
        later, pl = r.new("capability", "Enterprise SSO", "--traces", goal, "--horizon", "later")
        dom, pd = r.new("domain", "Payments")
        adr, pa = r.new("adr", "Services per capability", "--traces", cap, "--platform")
        svc, ps = r.new("component", "Checkout API", "--domain", "payments", "--traces", f"{cap},{adr}")
        fr, pf = r.new("requirement", "Place order", "--component", "checkout-api", "--traces", cap)
        for p in (pv, pg, pc, pl, pd, pa, ps, pf):
            r.fill(p, status="proposed", horizon="now" if p not in (pl,) else "later")
        r.set(pd, owner="payments-team")
        r.set(ps, owner="payments-team", code_paths=["services/checkout/**"])
        code, out = r.approve(vis, goal, cap, later, dom, adr, svc, fr)
        self.assertEqual(code, 0, out)
        return dict(vis=vis, goal=goal, cap=cap, later=later, adr=adr, svc=svc, fr=fr, pf=pf, ps=ps, pa=pa, pl=pl)

    def test_documents_land_in_their_scope(self):
        r = self.r
        ids = self.spine()
        self.assertTrue(self.rel(ids["pf"]).startswith("docs/domains/payments/components/checkout-api/requirements/"))
        self.assertEqual(self.rel(ids["pa"]).split("/")[1], "platform")
        wi, pw = r.new("work", "Place order API", "--kind", "feature", "--traces", ids["fr"])
        self.assertIn("components/checkout-api/work/", self.rel(pw), "inferred from the traced FR")
        m, pm = r.new("requirement", "Cart rules", "--component", "checkout-api", "--module", "cart",
                      "--traces", ids["cap"])
        self.assertIn("checkout-api/modules/cart/requirements/", self.rel(pm))
        xch, px = r.new("xchange", "Cash on delivery", "--traces", ids["cap"], "--request", "COD chai")
        self.assertTrue(self.rel(px).startswith("docs/product/changes/"))
        self.assertIn("COD chai", px.read_text(encoding="utf-8"))
        out = r.cli("validation", wi, "--kind", "test-first", "--validator", "v").stdout
        self.assertIn("components/checkout-api/validations/", out)
        res = r.cli("new", "requirement", "X", "--component", "nope", check=False)
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("unknown component", res.stderr)

    def test_lifecycle_map_codeowners_what_if(self):
        r = self.r
        ids = self.spine()
        life = r.cli("lifecycle").stdout
        self.assertIn("16. Knowledge & governance", life)
        self.assertIn("checkout", r.cli("lifecycle", "--component", "checkout-api").stdout.lower())
        mp = r.cli("map").stdout
        self.assertIn("NOW", mp)
        self.assertIn("LATER", mp)
        self.assertIn("runway: none", mp)
        own = r.cli("codeowners", "--governance", "@cto").stdout
        self.assertIn("/docs/domains/payments/components/checkout-api/  @payments-team", own)
        self.assertIn("/services/checkout/  @payments-team", own)
        wi, pw = r.new("work", "Place order API", "--kind", "feature", "--traces", ids["fr"])
        wf = r.cli("impact", ids["fr"], "--what-if").stdout
        self.assertIn(wi, wf)
        self.assertIn("checkout-api  owner: payments-team", wf)
        self.assertIn("Nothing was changed", wf)

    def test_shaping_lint(self):
        r = self.r
        ids = self.spine()
        codes = lambda: [i["code"] for i in __import__("json").loads(r.cli("lint", "--json", check=False).stdout)]
        self.assertIn("RUNWAY", codes(), "later capability not considered by any ADR")
        adr2, pa2 = r.new("adr", "Identity provider abstraction", "--traces", ids["cap"], "--platform")
        r.set(pa2, runway=[ids["later"]])
        self.assertNotIn("RUNWAY", codes())
        # ambiguity, R1
        fr2, p2 = r.new("requirement", "Search", "--component", "checkout-api", "--traces", ids["cap"])
        p2.write_text(p2.read_text(encoding="utf-8").replace(
            "## Description\n", "## Description\nResults must be fast and user-friendly, etc.\n", 1), encoding="utf-8")
        lint = r.cli("lint", check=False).stdout
        self.assertRegex(lint, r"AMBIGUOUS\s+" + fr2 + r".*'fast'")
        # decision briefs
        q, pq = r.new("question", "Link lifetime?", "--component", "checkout-api")
        self.assertNotIn("DECISION_BRIEF", codes(), "template has Options and Recommendation")
        txt = pq.read_text(encoding="utf-8")
        pq.write_text(re.sub(r"## Options.*?(?=## Answer)", "", txt, flags=re.S), encoding="utf-8")
        self.assertIn("DECISION_BRIEF", codes())
        # assumptions
        asm, pa = r.new("assumption", "Under 50 rps for a year")
        r.set(ids["pf"], traces=[ids["cap"], asm])
        r.set(pa, status="invalidated")
        self.assertIn("ASSUMPTION_INVALIDATED", codes())
        # waiver
        wv, pw = r.new("waiver", "Mongo for catalog", "--traces", ids["adr"])
        self.assertIn("WAIVER_EXPIRY", codes())
        r.set(pw, expires="2020-01-01", status="proposed")
        r.fill(pw)
        self.assertEqual(r.approve(wv)[0], 0)
        self.assertIn("WAIVER_EXPIRED", codes())

    def test_readiness_and_test_first_gates(self):
        r = self.r
        ids = self.spine()
        wi, pw = r.new("work", "Place order API", "--kind", "feature", "--traces", ids["fr"])
        r.fill(pw, status="proposed", scope=["services/checkout/**"])
        self.assertEqual(r.approve(wi, packet=True)[0], 0)
        out = r.cli("validation", wi, "--kind", "spec", "--validator", "v").stdout
        r.set(r.dir / re.search(r"created: (\S+)", out).group(1), verdict="pass", status="final")
        r.set(pw, status="in-progress", assignee="impl")
        lint = r.cli("lint", check=False).stdout
        self.assertIn("READINESS", lint)
        self.assertIn("TEST_FIRST", lint)
        rdy, pr = r.new("readiness", "Order slice", "--traces", wi)
        self.assertIn("checkout-api/readiness/", self.rel(pr))
        r.fill(pr, status="proposed")
        self.assertEqual(r.approve(rdy)[0], 0)
        out = r.cli("validation", wi, "--kind", "test-first", "--validator", "v").stdout
        r.set(r.dir / re.search(r"created: (\S+)", out).group(1), verdict="pass", status="final")
        lint = r.cli("lint", check=False).stdout
        self.assertNotIn("READINESS", lint)
        self.assertNotIn("TEST_FIRST", lint)
        cfg = r.dir / ".stratum/config.toml"
        cfg.write_text(cfg.read_text(encoding="utf-8").replace('test_first = "warn"', 'test_first = "error"'),
                       encoding="utf-8")
        sp, ps = r.new("work", "Try a cache", "--kind", "spike", "--traces", ids["fr"])
        self.assertIn("## Question to answer", ps.read_text(encoding="utf-8"))

    def test_contract_consumers_must_approve_breaking_changes(self):
        r = self.r
        ids = self.spine()
        web, pwb = r.new("component", "Checkout web", "--domain", "payments", "--kind", "web-app",
                         "--traces", f"{ids['cap']},{ids['adr']}")
        r.fill(pwb, status="proposed", owner="web-team")
        self.assertEqual(r.approve(web)[0], 0)
        self.assertIn("kind: web-app", pwb.read_text(encoding="utf-8"))
        ct, pc = r.new("contract", "Orders API", "--traces", ids["svc"])
        self.assertIn("checkout-api/contracts/", self.rel(pc))
        r.fill(pc, status="proposed", consumers=[web], breaking="true")
        self.assertEqual(r.approve(ct)[0], 0)
        self.assertIn("CONTRACT_CONSUMER", r.cli("lint", check=False).stdout)


class Migrate(unittest.TestCase):
    def test_by_type_project_moves_without_breaking_approvals(self):
        r = Repo()
        try:
            r.cli("init", "--tools", "agents")
            con = next((r.dir / "docs/00-governance").glob("CON-0001*.md"))
            r.fill(con, status="proposed")
            r.approve("CON-0001")
            vis, pv = r.new("vision", "V")
            goal, pg = r.new("goal", "G", "--traces", vis)
            cap, pc = r.new("capability", "C", "--traces", goal)
            adr, pa = r.new("adr", "A", "--traces", cap)
            svc, ps = r.new("service", "Links service", "--traces", f"{cap},{adr}")
            fr, pf = r.new("requirement", "F", "--traces", cap)
            for p in (pv, pg, pc, pa, ps, pf):
                r.fill(p, status="proposed")
            self.assertEqual(r.approve(vis, goal, cap, adr, svc, fr)[0], 0)
            sh(r.dir, "git", "add", "-A")
            sh(r.dir, "git", "commit", "-qm", "base")
            dry = r.cli("migrate", "layout", "--dry-run").stdout
            self.assertIn("would move", dry)
            self.assertTrue(pf.exists())
            r.cli("migrate", "layout")
            self.assertTrue(list((r.dir / "docs/components/links-service/requirements").glob(f"{fr}-*.md")))
            self.assertTrue(list((r.dir / "docs/product/capabilities").glob(f"{cap}-*.md")))
            self.assertIn('mode = "scoped"', (r.dir / ".stratum/config.toml").read_text(encoding="utf-8"))
            errors, _ = r.lint_codes()
            self.assertEqual(errors, [], errors)
            self.assertIn("R  docs/", sh(r.dir, "git", "status", "--short").stdout)
        finally:
            r.cleanup()


class Routing(unittest.TestCase):
    def test_shape_and_elicit_intents(self):
        r = Repo()
        try:
            r.cli("init", "--tools", "agents")
            out = r.cli("route", "facebook level auth lagbe, but prothome signin signup mfa korte cai").stdout
            self.assertIn("stratum-shape", out.splitlines()[1])
            out = r.cli("route", "login e ki ki hote pare scenario gulo dekho").stdout
            self.assertIn("stratum-elicit", out.splitlines()[1])
        finally:
            r.cleanup()


if __name__ == "__main__":
    unittest.main()
