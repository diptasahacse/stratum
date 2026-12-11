# Stratum — বাংলা গাইড

Stratum হলো একটা **documentation-first, approval-gated agentic workflow**। এটা দিয়ে AI agent-দের
সাহায্যে ছোট project থেকে শুরু করে Facebook, Google বা Shopify মাপের বিশাল system বানানো আর চালানো যায়।
যেকোনো AI tool-এ চলে: Claude Code, Codex, Cursor, GitHub Copilot, Gemini CLI, Windsurf ইত্যাদি।

## মূল ধারণা

- **Document-ই সত্যের উৎস।** আগে vision, তারপর analysis, architecture আর plan লেখা হয়। Code বানানো হয় approved document থেকে।
- **কিছুই আন্দাজে হয় না।** কোনো তথ্য না জানলে agent প্রশ্ন (Q) তৈরি করে আর কাজ থামিয়ে রাখে।
- **Agent প্রস্তাব দেয়, মানুষ সিদ্ধান্ত নেয়।** প্রতিটা decision-এ option, trade-off table আর recommendation থাকে।
  Approve শুধু মানুষ করতে পারে: terminal থেকে `stratum approve`, বা PR-এ `/stratum approve` comment করে।
- **Approve হলে জমে যায়।** Approve-এর সময় document-এর content hash রাখা হয়। পরে কেউ চুপচাপ বদলালে lint ধরে ফেলে।
  বদলাতে হলে change request (CR) লাগে।
- **কোনো command মনে রাখতে হবে না।** User বাংলা, English বা মিশিয়ে স্বাভাবিকভাবে কথা বললেই agent বুঝে নেয়
  কোন বিষয়ে কথা হচ্ছে, আর সেই অনুযায়ী কাজ করে।

## Install (যেকোনো AI tool-এ)

আপনি যে tool ব্যবহার করেন, সেই অনুযায়ী একটা উপায় বেছে নিন:

```text
# Claude Code (session-এর ভেতরে)
/plugin marketplace add diptasahacse/stratum
/plugin install stratum@stratum

# Codex / Copilot CLI
codex plugin marketplace add diptasahacse/stratum    && codex plugin add stratum@stratum
copilot plugin marketplace add diptasahacse/stratum  && copilot plugin install stratum@stratum

# Gemini CLI
gemini extensions install ./integrations/gemini

# Agent Skills চেনে এমন যেকোনো tool (Command Code, Puku CLI, Cursor, OpenCode, Windsurf, Kiro...)
python3 install.py --global-skill

# সরাসরি repo-তে (আগে preview দেখে নিন)
python3 install.py <আপনার-repo> --dry-run
python3 install.py <আপনার-repo> --tools auto --ci github --hooks
```

প্রথম চারটা উপায়ে install করার পর যেকোনো repo-তে শুধু বলুন *"ei repo te Stratum setup koro"*। Setup skill আগে
দেখাবে কোন কোন file বসবে, আপনার অনুমতি নেবে, তারপর install করবে।

- `.stratum/` folder তৈরি হয়। AGENTS.md-এ Stratum-এর অংশ যোগ হয়, আপনার আগের লেখা থাকে।
- `--tools auto` repo-তে আর PATH-এ কোন কোন tool আছে দেখে নিজেই সেগুলো wire করে: skills, subagent, MCP server আর hook।
- আপনার code-এ কোনো হাত পড়ে না। CI শুরুতে "warn" mode-এ থাকে, তাই কারো কাজ আটকায় না।
- Windows-এ `python3`-এর জায়গায় `py` বা `python` লিখুন।
- Stratum আছে [github.com/diptasahacse/stratum](https://github.com/diptasahacse/stratum)-এ। নিজের fork publish করলে একবার `python3 scripts/build_integrations.py --repo <owner>/<name>` চালান, সব package-এ নতুন ঠিকানা বসে যাবে।
- অচেনা tool? `stratum tools custom`, `stratum mcp-config` বা `stratum prompt` দেখুন (docs site-এর "যেকোনো AI tool-এ" page)।

সব ঠিক আছে কিনা দেখতে: `python3 .stratum/bin/stratum.py doctor`

## Layer-গুলো

| Layer | কী হয় | Document |
|---|---|---|
| 0 Governance | Project-এর নিয়ম, কে কী approve করবে | constitution (CON) |
| 1 Vision | কী আর কেন বানাব, কাদের জন্য, সফলতা কীভাবে মাপব | VIS, GOAL, PER |
| 2 Analysis | Vision বাস্তবে কীভাবে সম্ভব: domain, feasibility, capacity, FR, NFR | ANA, CAP, FR, NFR, RISK |
| 3 Architecture | কীভাবে বানাব আর কেন: service, data consistency (CAP), SLO/SLA/SLI, tech selection | ARC, ADR, SVC, SLO |
| 4 Planning | ঠিক কী কাজ, কোন scope-এ | WI, TASK, INIT |
| 5 Implementation | Code, আলাদা validator দিয়ে যাচাই | VAL |

প্রতিটা document `traces` দিয়ে তার উপরের document-এর সাথে যুক্ত। `stratum trace <ID>` চালালে
code-এর কাজ থেকে vision পর্যন্ত পুরো chain দেখা যায়।

### 0.5-এ নতুন

- **Component অনুযায়ী document**: প্রতিটা component-এর সব document এক folder-এ
  (`docs/domains/<domain>/components/<component>/`)। পুরনো project সরাতে `stratum migrate layout`।
- **১৬ ধাপের lifecycle** (`stratum lifecycle`), নতুন document type: elicitation, assumption, contract, test plan,
  readiness, release, runbook, incident, waiver ইত্যাদি।
- **Horizon** (now/next/later/someday): বড় idea থেকে আজ কী বানাব ঠিক করা, `stratum map`, পরের জিনিসের জন্য runway।
- **পুরোপুরি বোঝা**: ৭ ধরনের scenario, option আর agent-এর recommendation সহ প্রশ্ন, playback, আর ELC record।
- **Code-এর আগে সব**: assumption, `stratum impact --what-if`, readiness review, test-first round।

## যেকোনো request থেকে PR

User যা-ই চাক, agent সেটাকে একটা **work item (WI)** বানায়, ধরন (kind) আর tier ঠিক করে। তারপর
নিচের ধাপগুলো চলে:

intake → প্রশ্ন (শুধু যা জানা নেই) → spec packet → **checkpoint 1: approve** → spec validation → code →
code validation → `stratum pr body` → **checkpoint 2: PR review আর merge**

| ধরন | Code-এর আগে লাগবে | Validator যে প্রমাণ চাইবে |
|---|---|---|
| feature | FR, acceptance criteria, দরকার হলে ADR | প্রতিটা criterion-এর test |
| bugfix | reproduce করার ধাপ, root cause | আগে fail করা test এখন pass করে |
| improvement / refactor | behaviour বদলাবে না, এটা লেখা | পুরনো test না বদলে pass |
| dependency (package upgrade) | package তালিকা, changelog, CVE, license | build, test, `deps check` |
| performance | মাপা baseline আর target | একই পদ্ধতিতে আগে-পরের মাপ |
| security | vulnerability, severity | exploit test fix-এর পর fail করে |
| migration | plan, rollback, backup, dry run | dry-run output |
| infra | change, environment, rollback | plan/apply output |
| hotfix | আগে fix, নির্দিষ্ট দিনের মধ্যে postmortem | regression test, postmortem |
| docs | — | lint |

এর পাশাপাশি CI তিনটা জিনিস enforce করে:

- Approve হওয়া scope-এর বাইরে কোনো file বদলানো যাবে না (`stratum scope`)।
- `packages:`-এ লেখা নেই এমন package যোগ বা upgrade করা যাবে না (`stratum deps check`)।
- API ভাঙলে approved CR লাগবে (`stratum contracts check`)।

## Existing project-এ adopt করা

1. **Install**: code-এ হাত পড়ে না, CI warn mode-এ থাকে।
2. **Bootstrap**: `stratum scan` repo-র তালিকা বানায়। Agent তা থেকে as-is architecture, প্রতিটা service-এর
   document (`code_paths` সহ) আর retroactive ADR লেখে। আপনি ধাপে ধাপে approve করেন।
3. **Work flow**: প্রতিটা নতুন কাজ উপরের flow দিয়ে যায়। যেখানে হাত পড়ে, শুধু সেখানকার document আরও বিস্তারিত হয়।
4. **Enforce**: `[ci] mode = "enforce"`, CODEOWNERS আর PR approval চালু করুন।
5. **Full**: critical service-এর NFR আর SLO। `STATUS.md`-এর "Adoption coverage" অংশে দেখা যায় কতটা হলো।

## বিশাল সংস্থার জন্য (হাজার service, শত শত team)

- **Registry repo**: org-এর vision, domain map, platform ADR, tech radar, আর সব repo-র service catalog এক জায়গায়।
- **`extends = ["registry:config/org.toml"]`**: org policy একবার লিখলে সব repo-তে বসে যায়। `locked` key কোনো repo দুর্বল করতে পারে না।
- **Namespace ID** (PAY-FR-0001): parallel team-এর মধ্যে ID collision হয় না। হলে `stratum renumber --fix-duplicates` ঠিক করে।
  Approval log-এ union merge, তাই conflict হয় না।
- **Cross-repo trace আর impact**: `stratum impact` অন্য repo-র document আর API consumer-দেরও দেখায়। `stratum graph` দেখায় dependency।
- **Approval rule**: group, quorum (যেমন ARB থেকে ২ জন), separation of duties, RFC period, delegation, SLA।
- **Tech radar, fitness function, SLO error budget**: budget শেষ হলে নতুন feature-এর কাজ আটকে যায়।
- **Initiative**: অনেক repo জুড়ে একটা কাজ track করা যায়।
- **Audit export, metrics, MCP server, fleet upgrade।**

## Agent-এর memory

| File | কী থাকে |
|---|---|
| `foundation.md` | বারবার লাগে এমন fact, প্রতিটার সাথে `[src: ID]` |
| `preferences.md` | আপনি কীভাবে কাজ পছন্দ করেন। Agent প্রস্তাব দেয়, আপনি confirm করেন |
| `working.md` | কাজ কোথায় থেমেছে, পরের ধাপ কী। অন্য tool-এ খুললেও সেখান থেকে শুরু হয় |
| `index.md` | সব document-এর তালিকা। বড় project-এ domain অনুযায়ী ভাগ করা |

## ভাষা

`config.toml`-এর `[language]` অংশে `discussion = "mirror"` থাকলে agent আপনি যে ভাষায় বা মিশ্রণে লেখেন সেভাবেই
উত্তর দেয়: বাংলা, English, বা Banglish। Document কোন ভাষায় লেখা হবে সেটা `documents` দিয়ে ঠিক হয়।
Technical শব্দ সবসময় English-এ থাকে।

## দরকারি command (মানুষের জন্য)

| Command | কাজ |
|---|---|
| `stratum next` | এখন কী করতে হবে |
| `stratum status` | `STATUS.md` আপডেট: gate, approval-এর অপেক্ষা, coverage, metrics |
| `stratum approve <ID> [--packet]` | Approve (শুধু মানুষ) |
| `stratum trace <ID>` / `impact <ID>` | কেন আছে, আর বদলালে কী কী প্রভাবিত হবে |
| `stratum search "..."` | Document খোঁজা |
| `stratum metrics` / `audit export` | মাপকাঠি আর audit-এর প্রমাণ |
| `stratum doctor` | installation ঠিক আছে কিনা: engine, git hook, CI, প্রতিটা tool |
| `stratum tools list` / `tools add <id>` | কোন AI tool wire করা আছে, নতুন tool যোগ করা |

সুবিধার জন্য alias: `alias stratum="python3 .stratum/bin/stratum.py"`

## Documentation site

```bash
cd docs-site && npm install && npm run dev     # http://localhost:3000
```

## সৎ সীমাবদ্ধতা

- Terminal approval-এর TTY check আসল তালা না। আসল নিরাপত্তা আসে CODEOWNERS, protected branch আর PR approval থেকে।
- Intent routing keyword-ভিত্তিক সাহায্যকারী মাত্র। শেষ বিচার agent নিজে করে।
- Agent-side hook শুধু সেই tool-গুলোতে কাজ করে যারা hook support করে (Claude Code, Codex, Command Code, Puku CLI, Gemini CLI, Cursor)। Python না থাকলে hook চুপ থাকে, কিছু আটকায় না। বাকি সবার জন্য git hook আর CI-ই ভরসা।
- Stratum platform engineering বা SRE-র জায়গা নেয় না। এর কাজ decision, traceability আর approval সুসংগত রাখা।
