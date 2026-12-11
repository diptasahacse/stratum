#!/usr/bin/env python3
"""
Build the "Shortly" example project with the real Stratum engine, step by step, the way a person and an AI agent
would: vision (with horizons) -> elicitation and decision briefs -> analysis -> decision (with runway) -> a readiness
review -> test-first -> a feature work item -> a bugfix from a Banglish message -> pull requests. Stratum 0.5,
scoped layout: the component's documents live in docs/components/links-service/.

    python3 examples/shortly/build_example.py [OUT_DIR] [--snapshot]

OUT_DIR defaults to a temporary folder. Human approvals are simulated in-process (the real `stratum approve`
refuses to run without an interactive terminal). Every command's output is saved in OUT_DIR/.transcript/.
--snapshot copies the interesting files into examples/shortly/project/ (what the documentation shows).
"""
import builtins
import contextlib
import io
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
HUMAN = "dipta"


def sh(cwd, *args):
    r = subprocess.run(list(args), cwd=cwd, capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit(f"{args} failed:\n{r.stdout}\n{r.stderr}")
    return r.stdout


class Project:
    def __init__(self, path: Path):
        self.dir = path
        self.log = path / ".transcript"
        self.n = 0

    def cli(self, *args, save=None, ok=(0,)):
        r = subprocess.run([sys.executable, ".stratum/bin/stratum.py", *args], cwd=self.dir, capture_output=True,
                           text=True)
        if r.returncode not in ok:
            raise SystemExit(f"stratum {' '.join(args)} -> {r.returncode}\n{r.stdout}\n{r.stderr}")
        if save:
            self.save(save, f"$ stratum {' '.join(args)}\n{r.stdout}")
        return r.stdout

    def save(self, name, text):
        self.log.mkdir(exist_ok=True)
        self.n += 1
        (self.log / f"{self.n:02d}-{name}.txt").write_text(text, encoding="utf-8")

    def engine(self):
        sys.path.insert(0, str(self.dir / ".stratum" / "bin"))
        import stratum  # noqa: E402
        return stratum

    def doc(self, type_, title, body, *args, **fm):
        out = self.cli("new", type_, title, *args)
        m = re.search(r"^(\S+) created: (\S+)", out, re.M)
        did, path = m.group(1), self.dir / m.group(2)
        text = path.read_text(encoding="utf-8")
        head, _ = text.split("\n---\n", 1)
        head = head + "\n---\n"
        st = self.engine()
        fm.setdefault("owner", HUMAN)
        if re.search(r"^horizon:", head, re.M):
            fm.setdefault("horizon", "now")
        for k, v in fm.items():
            head = st.set_fm_field(head, k, v)
        head = re.sub(r"\{\{[^}]*\}\}", "-", head)
        path.write_text(head + f"\n# {title}\n\n" + body.strip() + "\n", encoding="utf-8")
        return did, path

    def set(self, path, **fm):
        st = self.engine()
        text = path.read_text(encoding="utf-8")
        for k, v in fm.items():
            text = st.set_fm_field(text, k, v)
        path.write_text(text, encoding="utf-8")

    def approve(self, *ids, packet=False):
        """A human at the terminal: `stratum approve ...` (typing the first ID to confirm)."""
        st = self.engine()
        orig_req, orig_input = st.require_human, builtins.input
        st.require_human = lambda action: None
        builtins.input = lambda prompt="": ids[0]
        try:
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
                code = st.main(["--root", str(self.dir), "approve", *ids, "--by", HUMAN]
                               + (["--packet"] if packet else []))
        finally:
            st.require_human, builtins.input = orig_req, orig_input
        self.save("approve", f"$ stratum approve {' '.join(ids)}{' --packet' if packet else ''}   (by {HUMAN})\n"
                  + buf.getvalue())
        if code != 0:
            raise SystemExit(f"approve {ids} failed:\n{buf.getvalue()}")

    def write(self, rel, text):
        p = self.dir / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")

    def git(self, *args):
        return sh(self.dir, "git", *args)

    def validation(self, wid, kind, rows, verdict="pass"):
        out = self.cli("validation", wid, "--kind", kind, "--validator", "validator-agent")
        path = self.dir / re.search(r"created: (\S+)", out).group(1)
        text = path.read_text(encoding="utf-8")
        head = text.split("\n---\n", 1)[0] + "\n---\n"
        head = re.sub(r"\{\{[^}]*\}\}", "-", head)
        table = "| # | Check | Result | Evidence |\n|---|---|---|---|\n" + "".join(
            f"| {i} | {c} | pass | {e} |\n" for i, (c, e) in enumerate(rows, 1))
        title = {"spec": "Spec validation", "code": "Code validation", "test-first": "Test-first validation",
                 "walkthrough": "Scenario walkthrough", "doc-review": "Document review"}[kind]
        path.write_text(head + f"\n# {title}: {wid}\n\n## Checklist\n\n{table}\n## Verdict\n\n**{verdict}**. "
                        f"Validated in a fresh context by `validator-agent`, who did not write the item or the code.\n",
                        encoding="utf-8")
        self.set(path, verdict=verdict, status="final")
        return path


APP_V1 = '''"""Shortly: create short links and redirect them."""
import secrets
import sqlite3

ALPHABET = "abcdefghijkmnpqrstuvwxyz23456789"  # FR-0001: no look-alike characters (l, o, 0, 1)


class Shortly:
    def __init__(self, db=":memory:"):
        self.db = sqlite3.connect(db)
        self.db.execute("CREATE TABLE IF NOT EXISTS links (code TEXT PRIMARY KEY, url TEXT NOT NULL)")

    def shorten(self, url: str) -> str:
        if not url.startswith(("http://", "https://")):
            raise ValueError("only http(s) URLs can be shortened")  # FR-0001 AC2
        code = "".join(secrets.choice(ALPHABET) for _ in range(7))
        self.db.execute("INSERT INTO links VALUES (?, ?)", (code, url))
        return code

    def resolve(self, code: str):
        row = self.db.execute("SELECT url FROM links WHERE code = ?", (code,)).fetchone()
        return row[0] if row else None  # FR-0002: unknown code -> None -> HTTP 404
'''

TESTS_V1 = '''from shortly.app import Shortly
import pytest


def test_shorten_and_resolve():  # FR-0001 AC1, FR-0002 AC1
    s = Shortly()
    code = s.shorten("https://example.com/sale")
    assert len(code) == 7 and s.resolve(code) == "https://example.com/sale"


def test_rejects_non_http():  # FR-0001 AC2
    with pytest.raises(ValueError):
        Shortly().shorten("javascript:alert(1)")


def test_unknown_code_is_none():  # FR-0002 AC2
    assert Shortly().resolve("zzzzzzz") is None
'''


def build(out: Path):
    out.mkdir(parents=True, exist_ok=True)
    p = Project(out)
    p.git("init", "-q", "-b", "main")
    p.git("config", "user.email", "dipta@example.com")
    p.git("config", "user.name", HUMAN)
    p.write("README.md", "# Shortly\n\nShort links for small online shops.\n")
    p.write(".gitignore", ".transcript/\n__pycache__/\n")
    p.save("install", sh(ROOT, sys.executable, "install.py", str(out), "--tools", "claude,codex", "--hooks"))

    # --- Onboarding: the human sizes the process for a small project (config is human-owned)
    cfg = out / ".stratum/config.toml"
    t = cfg.read_text(encoding="utf-8").replace('name = "My Project"', 'name = "Shortly"', 1)
    t = re.sub(r'required_categories = \[[^\]]*\]', 'required_categories = ["performance", "security"]', t, count=1)
    t = re.sub(r'analysis_requires_kinds = \[[^\]]*\]', 'analysis_requires_kinds = []', t, count=1)
    t = re.sub(r'architecture_requires_kinds = \[[^\]]*\]', 'architecture_requires_kinds = []', t, count=1)
    cfg.write_text(t, encoding="utf-8")

    # --- Layer 0: the constitution (drafted by the installer, approved by the human)
    con = next(out.glob("docs/**/CON-0001*.md"))
    text = con.read_text(encoding="utf-8")
    text = text.replace("{{title}}", "Shortly constitution").replace("{{owner}}", HUMAN)
    con.write_text(re.sub(r"\{\{[^}]*\}\}", "dipta", text), encoding="utf-8")
    p.set(con, status="proposed")
    p.approve("CON-0001")

    # --- Layer 1: vision (from the interview with the user)
    vis, _ = p.doc("vision", "Shortly: short links for small shops", """
## Problem
Small online shops share long product URLs in Facebook posts and SMS. Long links look untrustworthy, get cut in
SMS, and the owner cannot tell which post brought the buyer.

## Vision statement
A shop owner turns any product link into a short, clean link in seconds, and the link always works.

## Target users
- PER-0001 Shop owner (sells on Facebook and a small website)

## Goals
- GOAL-0001 Share a short link in under 10 seconds

## Horizons
| Horizon | What | Why then |
|---|---|---|
| now | create short links, redirect them | the pain in the Discussion log |
| later | click analytics per link | owners asked "which post brought the buyer" - needs v1 usage first |
| someday | custom domains, QR codes | only if paying shops ask |

## Non-goals
- Custom domains and QR codes in the first release (someday, see Horizons)

## Constraints
- One developer, a 2-week first release, hosting under $10/month

## Assumptions
- Fewer than 10,000 links and 50 redirects/second in the first year (confirmed by the user, see Discussion log)

## Success metrics
- 50 shops create at least 10 links each in the first month

## Discussion log
- Interview with dipta: "facebook post e link onek boro dekhay, SMS e kete jay" - main pain confirmed.
""", status="proposed", summary="Short, trustworthy links for small shops")
    per, _ = p.doc("persona", "Shop owner", """
## Who
Runs a one-person shop, sells through Facebook posts and SMS, uses a phone more than a laptop.

## Jobs to be done
- Share a product link that looks clean and fits in one SMS

## Pain points
- Long links look like spam and get truncated
""", "--traces", vis, status="proposed", summary="One-person shop selling on Facebook and SMS")
    goal, _ = p.doc("goal", "Share a short link in under 10 seconds", """
## Outcome
From copying a product URL to having a short link takes under 10 seconds on a phone.

## Success metrics
- Median time to create a link < 10 s (measured in usability tests with 5 owners)

## Rationale
Speed is why owners would use this instead of pasting the long link.
""", "--traces", vis, "--priority", "must", status="proposed", summary="Short link in under 10 seconds")

    # --- Layer 2: analysis - capability, requirements, an NFR, and an open question
    cap, _ = p.doc("capability", "Link shortening", """
## Description
Create short links for URLs and redirect visitors to the original URL.

## Business value
Directly delivers GOAL-0001.

## Boundaries
In: create, redirect. Out: analytics, custom domains (non-goals in VIS-0001).
""", "--traces", goal, "--priority", "must", status="proposed", summary="Create and redirect short links")
    later, _ = p.doc("capability", "Click analytics", """
## Description
Show the owner how many clicks each link got, per day. Horizon: later (see VIS-0001 Horizons).

## Business value
Answers "which post brought the buyer" - the second half of the problem in VIS-0001.

## Boundaries
Only counts and dates; no personal data about buyers.
""", "--traces", goal, "--priority", "could", "--horizon", "later", status="proposed", horizon="later",
        summary="Clicks per link per day (later)")
    # the component exists from the start, so its documents are created in its folder
    svc, svc_path = p.doc("component", "Links service", """
## Responsibility
Create short codes and resolve them.
""", "--traces", cap, status="proposed", code_paths=["src/shortly/**"], summary="Creates and resolves short links")
    q, qp = p.doc("question", "How long does a short link live?", """
## Question
Should short links expire?

## Context
Affects storage and FR-0001. Asked by the analyst agent during elicitation; nothing in VIS-0001 answers it.

## Why it matters
Expiring links free storage, but a printed or shared link that stops working hurts the shop's trust.

## Options
| Option | Pros | Cons | Later impact |
|---|---|---|---|
| A. Never expire | simplest; old posts keep working | storage grows | none below 10k links |
| B. Expire after 1 year | bounded storage | old Facebook posts break | needs a renewal feature |
| C. Owner chooses | flexible | more UI for v1 | small |

## Recommendation
A, confidence high: under 10,000 links the storage cost is negligible, and broken links are the main fear.

## Answer
A - links never expire in the first release (dipta).
""", "--blocks", cap, "--component", "links-service", status="answered", summary="Links never expire in v1")
    elc, _ = p.doc("elicitation", "Shortening and redirecting links", f"""
## Topic
"facebook post e link onek boro dekhay, SMS e kete jay" - short links that always work ({cap}).

## Scenarios
| # | Kind | Scenario | Answered by |
|---|---|---|---|
| S1 | normal | owner pastes a product URL on a phone, shares the code in SMS | FR-0001 |
| S2 | normal | buyer opens the short link and lands on the product | FR-0002 |
| S3 | edge | buyer types the code; the phone capitalises the first letter | FR-0001 business rule (lowercase alphabet) |
| S4 | failure | the code does not exist (typo) | FR-0002 AC2 (404) |
| S5 | abuse | someone shortens a `javascript:` URL to attack buyers | security NFR |
| S6 | scale | a sale post brings 50 clicks per second | performance NFR |
| S7 | future | owner wants to see clicks per post | {later} (horizon later) |

## Questions and answers
- {q}: do links expire? Recommendation A (never). Answer: A.

## Playback
What I understood: owners need a 7-character code that fits in SMS and reads well aloud; buyers must always land
on the product; only web links; analytics, custom domains and QR codes wait. dipta: "thik, analytics pore."

## Decisions
- Links never expire ({q}). Analytics is a later horizon ({later}); today's design must keep a place for click events.
""", "--traces", cap, "--component", "links-service", status="proposed", topic="link shortening",
        summary="Seven scenarios, one decision brief, playback confirmed")
    fr1, _ = p.doc("requirement", "Create a short link", f"""
## Description
As a shop owner, I want to paste a product URL and get a 7-character short code, so that the link fits in an SMS.

## Acceptance criteria
1. **Given** a valid http(s) URL **when** the owner submits it **then** a 7-character code is returned and stored.
2. **Given** a URL that is not http(s) **when** it is submitted **then** it is rejected with a clear error.

## Business rules
- Codes avoid look-alike characters (l, o, 0, 1) - owners read them aloud on the phone.
- Links never expire ({q}).
""", "--traces", cap, "--component", "links-service", "--priority", "must", status="proposed",
        summary="Paste a URL, get a 7-character code")
    fr2, _ = p.doc("requirement", "Redirect a short link", """
## Description
As a buyer, I want the short link to open the shop's product page, so that I can buy.

## Acceptance criteria
1. **Given** an existing code **when** it is opened **then** the visitor is redirected (HTTP 302) to the original URL.
2. **Given** an unknown code **when** it is opened **then** an HTTP 404 page is shown.
""", "--traces", cap, "--component", "links-service", "--priority", "must", status="proposed",
        summary="Open a code, land on the product")
    nfr, _ = p.doc("nfr", "Redirect latency", """
## Requirement
Redirects must not add noticeable delay on a mobile connection.

## Measurable target
p95 server-side redirect time < 50 ms at 50 requests/second.

## Verification
Load test in CI (k6, 50 rps for 60 s) before each release.
""", "--kind", "performance", "--traces", cap, "--component", "links-service", "--priority", "must", status="proposed",
        summary="p95 redirect < 50 ms at 50 rps")

    nfr2, _ = p.doc("nfr", "Only web links can be shortened", """
## Requirement
Short links must never redirect to scripts or local files (no `javascript:`, `data:`, `file:` URLs).

## Measurable target
100% of non-http(s) URLs rejected; covered by an automated test.

## Verification
Unit test `test_rejects_non_http` in CI on every pull request.
""", "--kind", "security", "--traces", cap, "--component", "links-service", "--priority", "must", status="proposed",
        summary="Reject non-http(s) URLs")

    # --- Layer 3: one decision and the service it shapes
    adr, _ = p.doc("adr", "One small service with SQLite", f"""
## Context
{fr1}, {fr2} and {nfr} at fewer than 10,000 links and 50 rps, built by one developer.

## Decision drivers
1. Time to first release (weight 3)  2. Hosting cost (weight 2)  3. Meets {nfr} (weight 3)

## Considered options
| Option | Time | Cost | Latency | Score |
|---|---|---|---|---|
| A. One service + SQLite | 3 | 3 | 3 | 24 |
| B. Service + PostgreSQL + Redis cache | 2 | 1 | 3 | 17 |
| C. Serverless + DynamoDB | 1 | 2 | 2 | 13 |

## Decision
Option A, recommended by the architect agent and chosen by dipta.

## Trade-offs
Single node: no horizontal scaling. Acceptable below 500 rps; revisit with a change request above that.

## Consequences
Back up the SQLite file daily. The data model stays portable to PostgreSQL.

## Runway
{later} (click analytics, horizon later): the redirect path must be able to emit a click event without slowing the
redirect - a later change can add an append-only `clicks` table or a queue. Nothing here blocks it.
""", "--traces", f"{fr1},{fr2},{nfr},{nfr2}", "--component", "links-service", status="proposed", runway=[later],
        summary="Start with one service and SQLite")
    head = svc_path.read_text(encoding="utf-8").split("\n---\n", 1)[0] + "\n---\n"
    svc_path.write_text(head + "\n# Links service\n\n" + f"""## Responsibility
Create short codes and resolve them ({fr1}, {fr2}).

## Owned data
`links(code PRIMARY KEY, url)` in SQLite.

## Interfaces
`POST /links {{url}} -> {{code}}`, `GET /{{code}} -> 302 | 404`.

## Dependencies
None.

## Consistency model
Single writer, strongly consistent.

## Scaling
Vertical only ({adr}).

## Failure modes
Disk full -> creation fails with 503; redirects keep working.

## Observability
Request log with latency; alert when p95 > 50 ms ({nfr}).
""".strip() + "\n", encoding="utf-8")
    p.set(svc_path, traces=[cap, adr])
    p.cli("check", fr1, save="check", ok=(0, 1))
    p.cli("propose", vis, per, goal, cap, later, elc, fr1, fr2, nfr, nfr2, adr, svc, save="propose", ok=(0, 1))
    p.approve(vis, per, goal, cap, later, elc, fr1, fr2, nfr, nfr2, adr, svc)
    p.cli("map", save="map")
    p.cli("lifecycle", "--component", "links-service", save="lifecycle")
    p.cli("status")
    p.save("status-after-design", (out / "STATUS.md").read_text(encoding="utf-8"))
    p.cli("status")
    p.git("add", "-A")
    p.git("commit", "-qm", "Stratum: vision, analysis and design for Shortly")

    # --- Layer 4/5: a feature work item, end to end
    p.cli("route", "ebar link shorten ar redirect er feature ta banai", save="route-feature")
    wi1, w1 = p.doc("work", "Shorten and redirect links", f"""
## Request
ebar link shorten ar redirect er feature ta banai

## Goal
Owners can create short links ({fr1}) and buyers are redirected ({fr2}).

## Context
- FRs: {fr1}, {fr2}  - Design: {adr}, {svc}  - NFR: {nfr}

## Acceptance criteria
1. All acceptance criteria of {fr1} and {fr2}, each with an automated test.

## Test plan
- Unit: `tests/test_app.py` (shorten, reject non-http, unknown code)
- NFR: k6 redirect test (release pipeline)

## Out of scope
- HTTP layer polish, analytics
""", "--kind", "feature", "--traces", f"{fr1},{fr2}", status="proposed",
        scope=["src/shortly/**", "tests/**"], summary="First version of shortening and redirects")
    tpl, _ = p.doc("test-plan", "Shortening and redirects", f"""
## Scope
{wi1}: {fr1} and {fr2}, and the security NFR {nfr2}.

## Acceptance tests
| AC | Test | Fails before code? |
|---|---|---|
| {fr1} AC1 | `test_shorten_and_resolve` | yes (no module) |
| {fr1} AC2 / {nfr2} | `test_rejects_non_http` | yes |
| {fr2} AC1 | `test_shorten_and_resolve` | yes |
| {fr2} AC2 | `test_unknown_code_is_none` | yes |

## Scenario coverage
{elc}: S1, S2 -> `test_shorten_and_resolve`; S4 -> `test_unknown_code_is_none`; S5 -> `test_rejects_non_http`;
S3 -> follow-up regression test if it appears in practice; S6 -> k6; S7 -> out of scope (later).

## Non-functional tests
{nfr}: k6, 50 rps for 60 s, p95 < 50 ms, in the release pipeline.

## Test data
Example URLs only; no real shop data.
""", "--traces", wi1, status="proposed", summary="Four acceptance tests written before the code, plus k6")
    rdy, _ = p.doc("readiness", "Shortening and redirects", f"""
## Decisions
{adr} (one service + SQLite), {q} (links never expire), {fr1}, {fr2}, {nfr}, {nfr2} - all approved.

## Open items
None.

## Assumptions
Under 10,000 links and 50 rps in the first year (VIS-0001, confirmed by dipta).

## Test plan
{tpl}: four acceptance tests, written first and failing.

## Impact
`stratum impact {fr1} --what-if`: only {wi1} and {svc}; no other component.

## Sign-off
Ready to build once dipta approves.
""", "--traces", wi1, status="proposed", summary="All decisions made, tests first, nothing open")
    p.approve(wi1, tpl, rdy, packet=True)
    branch = p.cli("pr", "branch", wi1).strip()
    p.git("checkout", "-qb", branch)
    p.validation(wi1, "spec", [("Unambiguous", f"{fr1} AC1-2, {fr2} AC1-2 are testable as written"),
                               ("Traceable", f"{wi1} -> {fr1}, {fr2} -> {cap} -> {goal} -> {vis}"),
                               ("Scope covers the work", "src/shortly/**, tests/**")])
    p.write("tests/test_app.py", TESTS_V1)
    p.validation(wi1, "test-first", [("Every AC has a test", f"{tpl} table: 4 of 4"),
                                     ("Tests fail before the code", "pytest: 3 errors (shortly.app missing)")])
    p.set(w1, status="in-progress", assignee="implementer-agent")
    p.write("src/shortly/__init__.py", "")
    p.write("src/shortly/app.py", APP_V1)
    p.cli("scope", wi1, "--base", "main", save="scope-feature")
    p.set(w1, status="in-review")
    p.validation(wi1, "code", [("Every AC has a passing test", "tests/test_app.py: 3 passed"),
                               ("Only scoped files changed", "`stratum scope` clean"),
                               ("No undeclared packages", "`stratum deps check`: no manifest changes")])
    p.set(w1, status="done")
    p.cli("pr", "body", wi1, "--base", "main", save="pr-feature")
    p.cli("status")
    p.git("add", "-A")
    p.git("commit", "-qm", f"{wi1}: shorten and redirect links")
    p.git("checkout", "-q", "main")
    p.git("merge", "-q", "--no-ff", branch, "-m", f"Merge {wi1}")

    # --- A bug report in Banglish becomes a bugfix work item
    msg = "customer bolche link e boro hater letter dile 404 ashche"
    p.cli("route", msg, save="route-bug")
    wi2, w2 = p.doc("work", "Uppercase short codes return 404", f"""
## Request
{msg}

## Reproduction
1. Create a link: code `abcd234`. 2. Open `/ABCD234` (phones auto-capitalise). 3. HTTP 404.

## Root cause
`resolve()` compares codes case-sensitively, but codes only ever contain lowercase letters ({fr1} business rule).

## Fix approach
Normalise the code to lowercase in `resolve()`. Add a regression test that fails before the fix.

## Acceptance criteria
1. **Given** code `abcd234` exists **when** `/ABCD234` is opened **then** the visitor is redirected ({fr2} AC1).
""", "--kind", "bugfix", "--traces", fr2, status="proposed", scope=["src/shortly/**", "tests/**"], severity="medium",
        summary="Codes typed in uppercase must still redirect")
    p.approve(wi2, packet=True)
    branch2 = p.cli("pr", "branch", wi2).strip()
    p.git("checkout", "-qb", branch2)
    p.validation(wi2, "spec", [("Reproducible", "steps 1-3 reproduce on main"),
                               ("Root cause stated", "case-sensitive lookup in resolve()")])
    p.validation(wi2, "test-first", [("Regression test written first", "test_uppercase_code_resolves"),
                                     ("It fails on main", "pytest: 1 failed (resolve('ABCD234') is None)")])
    p.set(w2, status="in-progress", assignee="implementer-agent")
    p.write("src/shortly/app.py", APP_V1.replace(
        '        row = self.db.execute("SELECT url FROM links WHERE code = ?", (code,)).fetchone()',
        '        code = code.lower()  # WI-0002: phones capitalise the first letter\n'
        '        row = self.db.execute("SELECT url FROM links WHERE code = ?", (code,)).fetchone()'))
    p.write("tests/test_app.py", TESTS_V1 + '''

def test_uppercase_code_resolves():  # WI-0002 regression: failed before the fix
    s = Shortly()
    code = s.shorten("https://example.com/sale")
    assert s.resolve(code.upper()) == "https://example.com/sale"
''')
    p.cli("scope", wi2, "--base", "main", save="scope-bug")
    p.set(w2, status="in-review")
    p.validation(wi2, "code", [("Regression test failed before, passes after",
                                "test_uppercase_code_resolves: FAIL on main, PASS on branch"),
                               ("Only scoped files changed", "`stratum scope` clean")])
    p.set(w2, status="done")
    p.cli("pr", "body", wi2, "--base", "main", save="pr-bug")
    p.cli("trace", wi2, save="trace-bug")
    p.cli("status")
    p.write(".stratum/memory/working.md", f"""# Working memory

<!-- Kept by the agent between sessions. Short, current, factual. -->

- Shipped: {wi1} (shorten + redirect), {wi2} (uppercase codes). Both merged to main.
- Next candidate (not approved): HTTP layer (`POST /links`, `GET /{{code}}`) - needs a work item.
- Before release: run the k6 redirect test for {nfr}.
""")
    p.cli("lint", save="lint")
    p.cli("next", save="next")
    p.git("add", "-A")
    p.git("commit", "-qm", f"{wi2}: uppercase codes resolve")
    p.git("checkout", "-q", "main")
    p.git("merge", "-q", "--no-ff", branch2, "-m", f"Merge {wi2}")
    r = subprocess.run([sys.executable, ".stratum/bin/stratum.py", "hook", "session-start", "--agent", "claude"],
                       cwd=out, input="", capture_output=True, text=True)
    p.save("session-start-hook", r.stdout)
    return p


SNAPSHOT = ["AGENTS.md", "CLAUDE.md", "README.md", "STATUS.md", "docs", "src", "tests", ".stratum/config.toml",
            ".stratum/approvals.jsonl", ".stratum/memory", ".transcript"]


def snapshot(out: Path):
    dest = HERE / "project"
    if dest.exists():
        shutil.rmtree(dest)
    for rel in SNAPSHOT:
        src = out / rel
        if src.is_dir():
            shutil.copytree(src, dest / rel, ignore=shutil.ignore_patterns("__pycache__"))
        elif src.exists():
            (dest / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dest / rel)
    print(f"snapshot -> {dest}")


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    out = Path(args[0]).resolve() if args else Path(tempfile.mkdtemp(prefix="shortly-"))
    if out.exists() and any(out.iterdir()):
        raise SystemExit(f"{out} is not empty")
    build(out)
    print(f"Shortly example built in {out} (transcript in {out / '.transcript'})")
    if "--snapshot" in sys.argv:
        snapshot(out)
