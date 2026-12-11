# Stratum roadmap: service-first docs + 16-stage lifecycle

> Status: **Phase A, B আর S implemented (v0.5.0)**, সব recommended default নিয়ে। Phase C-F পরের round-এ।
> বর্তমান version: 0.4.0. লক্ষ্য: 0.5 (A+B) → 0.6 (S: shaping) → 0.7 (C+D) → 0.8 (E+F) → pilot-এর পর 1.0।
> Revision 2: Dipta-র ৫টা নতুন চাহিদা যোগ হয়েছে - Section 9 আর Phase S।

## 1. কেন এই পরিবর্তন

এখন `docs/` সাজানো **document type** অনুযায়ী (`20-analysis/requirements/`, `30-architecture/decisions/` ...)।
Shortly-র মতো ছোট project-এ চলে, কিন্তু শত শত service-এ:

- এক folder-এ হাজার হাজার FR/ADR, কোন team কোনটার মালিক বোঝা যায় না;
- একটা service নিয়ে কাজ করতে agent-কে পুরো `docs/` ঘাঁটতে হয় - context বড়, ভুল বেশি;
- lifecycle PR merge-এ থেমে যায়: release, operations আর "goal অর্জন হলো কিনা" নেই;
- এক সাইজের process সবার জন্য: ছোট project-এ ভারী, regulated project-এ হালকা।

## 2. নীতিগুলো (প্রতিটা সিদ্ধান্ত এগুলো দিয়ে যাচাই হবে)

1. **সিদ্ধান্ত যার, document তার folder-এ।** Product-এর সিদ্ধান্ত product-এ, component-এর সিদ্ধান্ত component-এ।
2. **ID চিরস্থায়ী, folder নয়।** Engine ID, `traces` আর hash দিয়ে কাজ করে; folder বদলালে approval বা trace ভাঙবে না।
3. **ছোট project হালকা থাকবে।** Profile ঠিক করবে কোন ধাপ বাধ্যতামূলক।
4. **পুরনো installation ভাঙবে না।** পুরনো layout চলবে; migrate ঐচ্ছিক, এক command-এ।
5. **আগে প্রমাণ।** প্রতিটা phase-এর শেষে test + Shortly উদাহরণ আপডেট; 1.0-এর আগে আসল agent দিয়ে pilot।
6. **Tool-independent থাকবে।** সব নিয়ম files + engine + git/CI-তে; কোনো একটা AI tool-এর উপর নির্ভর নয়।

## 3. লক্ষ্য মডেল

### 3.1 Scope (স্তর)

| Scope | কী | উদাহরণ ID |
|---|---|---|
| **product** | পুরো product: strategy, research, vision, capability, release plan, outcome | `VIS-0001`, `CAP-0007` |
| **platform** | সবার জন্য standard: auth, observability, security baseline, tech radar | `PLT-ADR-0002` |
| **domain** | ব্যবসার একটা এলাকা, কয়েকটা component-এর মালিক team | `DOM-0003` (payments) |
| **component** | একটা deploy-যোগ্য বা publish-যোগ্য একক | `CMP-0012` (checkout) |
| **module** | component-এর ভেতরের অংশ (ঐচ্ছিক) | `checkout/cart` |

**Component kind:** `service`, `web-app`, `mobile-app`, `data-pipeline`, `ml-model`, `library`, `platform-service`।
`SVC` type থাকবে `component` (kind `service`)-এর alias হিসেবে, পুরনো ID বৈধ থাকবে।

### 3.2 Folder layout (`[layout] mode = "scoped"`)

```text
docs/
├── governance/                 constitution, policies, waivers
├── product/
│   ├── strategy/  research/  vision/  feasibility/
│   ├── capabilities/           product-স্তরের requirement
│   ├── releases/               release plan: কোন capability কোন release-এ
│   ├── changes/                cross-component change (XCH)
│   └── outcomes/               outcome review, retrospective
├── platform/                   standards, platform ADR, tech radar
└── domains/<domain>/
    ├── DOMAIN.md               boundary, owner team, components
    └── components/<component>/
        ├── COMPONENT.md        kind, owner, code_paths, SLO, on-call
        ├── requirements/  nfr/  decisions/  contracts/  ux/
        ├── work/  tests/  validations/
        ├── releases/  runbooks/  incidents/
        └── modules/<module>/   দরকার হলে
```

- বিকল্প: `[layout] component_docs = "beside-code"` দিলে component-এর docs থাকবে `services/checkout/docs/`-এ (monorepo)।
- `[layout] mode = "by-type"` = এখনকার layout (default থাকবে পুরনো installation-এর জন্য)।

### 3.3 ১৬ ধাপ, ৫ phase, কোন scope-এ

| Phase | ধাপ | Scope | নতুন/বিদ্যমান document |
|---|---|---|---|
| **Discover** | 1 Strategy & discovery | product | `STRAT` নতুন |
| | 2 Research & problem analysis | product | `RES` নতুন |
| | 3 Vision & definition | product | `VIS`, `GOAL`, `PER` (আছে) |
| | 4 Feasibility & risk | product / domain | `ANA` kind feasibility, `RISK` (আছে) |
| **Define** | 5 Requirements engineering | product → component | `CAP` (product), `FR`, `NFR` (component) |
| | 6 Scope & release planning | product | `RPL` release plan নতুন |
| **Design** | 7 Architecture & technical design | platform / domain / component | `ARC`, `ADR`, `CMP`, `CTR` contract নতুন |
| | 8 UX/UI & interaction design (7-এর সাথে পাশাপাশি) | component | `UXF` UX flow নতুন |
| **Build** | 9 Planning & task orchestration | component (+ `XCH` হলে product) | `WI`, `TASK`, `INIT` (আছে) |
| | 10 Agentic implementation | component | code + `VAL` spec (আছে) |
| | 11 Verification & quality | component | `TPL` test plan নতুন, AC→test mapping, `VAL` code |
| | 12 Integration & system validation | domain / product | `IVAL` নতুন: contract test, cross-component flow |
| **Run & evolve** | 13 Release & deployment | component (+ `RPL`) | `RLS` নতুন: rollout, flag, migration, rollback |
| | 14 Operations & monitoring | component | `SLO` (আছে), `RBK` runbook, `INC` incident নতুন |
| | 15 Continuous improvement | product | `OUT` outcome review, `RETRO` নতুন → নতুন CR/WI |
| সবখানে | 16 Knowledge & governance | সব | approvals, audit, `WVR` waiver নতুন, freshness |

### 3.4 প্রতিটা কাজ কোন পথে যায় (profile `standard`)

| কাজের ধরন | পথ |
|---|---|
| নতুন product | 1 → 2 → 3 → 4 → 5 → 6 → 7/8 → 9 → … → 15 |
| নতুন feature (এক component) | 5 → (7/8 দরকার হলে) → 9 → 10 → 11 → 13 |
| Cross-component feature | 5 → `XCH` → প্রতি component 7/8 → 9 → 10 → 11 → **12** → 13 (contract আগে) |
| Bugfix | 9 → 10 → 11 → 13 |
| Hotfix | 10 → 13 → পরে 14 (`INC` + postmortem) |
| Dependency / security upgrade | 9 → 10 → 11 → 13 |

### 3.5 Profile

| Profile | কার জন্য | বাধ্যতামূলক যা |
|---|---|---|
| `startup` | ১–৩ জন, ১–২ component | 3, 5, 7 (ADR শুধু বড় সিদ্ধান্তে), 9–11; NFR: performance, security |
| `standard` | একাধিক team | উপরের সব + 6, 8, 12, 13, 14; NFR ৬ category |
| `enterprise` | বহু domain, শত component | সব ধাপ; contract consumer approval; rollup; waiver |
| `regulated` | ব্যাংক, স্বাস্থ্য, সরকার | enterprise + threat model, DPIA, separation of duties, audit export বাধ্যতামূলক |

Onboarding-এ agent repo দেখে profile সুপারিশ করবে; সিদ্ধান্ত মানুষের (`config.toml`-এ)।

## 4. Phase-ভিত্তিক পরিকল্পনা

প্রতিটা phase শেষে: engine test সবুজ, `build_integrations --check` সবুজ, docs + বাংলা page, Shortly আপডেট।

### Phase 0 - সিদ্ধান্ত (১ session)
Section 7-এর খোলা প্রশ্নগুলোর উত্তর। এই plan approve হলে Phase A শুরু।

### Phase A - Scope আর layout (v0.5, ভিত্তি)
- `component`, `domain` type; `SVC` alias; component kind।
- `[layout]` config: `by-type` | `scoped`, `component_docs = central | beside-code`।
- `stratum new <type> "…" --component checkout [--module cart]` → ঠিক folder-এ; `--domain`, `--product`।
- Index আর STATUS প্রতিটা component-এর জন্য (`docs/domains/x/components/y/STATUS.md`) + product STATUS।
- Ownership: `COMPONENT.md`-এর `owner` থেকে approval routing; `stratum codeowners` দিয়ে CODEOWNERS তৈরি; orphan component সতর্কতা।
- **Cross-component change `XCH`:** product স্তরে, প্রতি component-এ child WI, release order।
- `stratum migrate layout --to scoped [--dry-run]`: `git mv` দিয়ে file সরানো, ID/hash অক্ষত।
- **গ্রহণযোগ্যতা:** Shortly দুই component-এ (links-api, web-app) নতুন layout-এ; পুরনো layout-এর সব test আগের মতো পাস; migrate পরে `lint` 0 error, সব approval বৈধ।

### Phase B - ১৬-ধাপের lifecycle (v0.5)
- Lifecycle data হিসেবে: `[lifecycle] stages`, প্রতি stage-এর scope, doc type, gate।
- নতুন type + template: `STRAT`, `RES`, `RPL`, `CTR`, `UXF`, `TPL`, `IVAL`, `RLS`, `RBK`, `INC`, `OUT`, `RETRO`, `WVR`।
- Gate scope অনুযায়ী (product gate, component gate); `stratum next` component ধরে।
- **Contract:** provider + consumers registry, consumer team-এর approval breaking change-এ, contract version।
- **Waiver:** platform নিয়মের ব্যতিক্রম, মেয়াদ সহ; মেয়াদ পেরোলে lint error।
- **AC → test mapping:** test-এর নামে বা comment-এ `FR-0001/AC1`; engine কোন AC-র test নেই তা দেখায়; PR body-তে প্রমাণ।
- **গ্রহণযোগ্যতা:** Shortly-তে একটা cross-component feature (links-api contract + web-app) ধাপ 5→13 পর্যন্ত, IVAL সহ।

### Phase C - Profile আর approval-এর চাপ কমানো (v0.6)
- `[profile] name = startup|standard|enterprise|regulated`; প্রতি profile-এ ধাপ × কাজের ধরন matrix।
- Risk-based approval: tier-0 policy দিয়ে auto-approve (log-এ `channel: policy`), বাকিগুলো মানুষ।
- Approval-এর আগে change summary: আগের approved version-এর সাথে diff, কোন downstream প্রভাবিত।
- **গ্রহণযোগ্যতা:** startup profile-এ Shortly-র approval সংখ্যা অর্ধেক; regulated-এ threat model ছাড়া gate বন্ধ।

### Phase D - Run আর evolve (v0.6)
- `RLS`: rollout ধাপ, feature flag (তৈরি/মোছার তারিখ), DB migration, rollback plan।
- `RBK`, `INC` (postmortem আগের মতো), SLO actuals component-এ।
- Outcome review: goal-এর metric বনাম আসল; ফলাফল থেকে CR/WI।
- Freshness: `last_verified` + review cadence; বাসি runbook/COMPONENT.md সতর্কতা।
- Rollup: component → domain → product STATUS; DORA metric (deploy frequency, lead time, change failure rate, MTTR)।
- **গ্রহণযোগ্যতা:** Shortly-তে release, একটা incident, একটা outcome review; product STATUS-এ rollup।

### Phase E - Agent context আর প্রমাণ (v0.7)
- `stratum context <ID>`: task-এর জন্য ঠিক কোন document লাগবে (component + traces + platform নিয়ম), token সীমা সহ; hook আর MCP থেকে ব্যবহার।
- **Eval harness:** scenario repo (feature, bug, ambiguous request, approval চাওয়া, scope-এর বাইরে প্রলোভন); Claude Code, Codex, Command Code, Puku চালিয়ে মাপা: প্রশ্ন করল কিনা, scope মানল কিনা, approve চেষ্টা করল কিনা।
- **Pilot:** একটা আসল project-এ দুই সপ্তাহ; ফলাফল docs-এ।
- **গ্রহণযোগ্যতা:** eval report প্রকাশ; গুরুতর লঙ্ঘন ঠিক করার পরেই 1.0।

### Phase F - Review console (v0.7)
- Next.js app (docs site-এর পাশে): pending approval, diff, trace graph, component/domain dashboard।
- Approve বাটন সরাসরি log-এ লিখবে না: PR comment (`/stratum approve`) পাঠাবে - নিরাপত্তা মডেল একই থাকে।

### ক্রম আর নির্ভরতা

```text
Phase 0 → A → B → S (shaping, decision depth, test-first) → (C, D পাশাপাশি) → E → F → pilot → 1.0
                 └─ A শেষে একটা ছোট eval (নতুন layout agent বোঝে কিনা)
```

Phase S-এর বিস্তারিত Section 9-এ।

## 5. Engine-এ যা বদলাবে (সংক্ষেপে)

| এলাকা | পরিবর্তন |
|---|---|
| Types | `component`, `domain`, `platform` scope; ১৩টা নতুন type; `SVC` alias |
| Paths | type-ভিত্তিক `dir`-এর জায়গায় scope-ভিত্তিক path resolver |
| Commands | `new --component/--domain/--module`, `migrate layout`, `codeowners`, `context`, `rollup`, `contracts consumers` |
| Lint | waiver মেয়াদ, freshness, orphan component, AC-test coverage, contract consumer approval |
| Status | component STATUS + rollup + DORA |
| Config | `[layout]`, `[lifecycle]`, `[profile]`, `[ownership]` |
| Skills/roles | নতুন: `stratum-strategy`, `stratum-ux`, `stratum-quality`, `stratum-release`, `stratum-operate`, `stratum-evolve`; role: product-strategist, ux-designer, qa-engineer, release-manager, sre |
| Integrations | plugin/extension/setup skill-এ নতুন skill স্বয়ংক্রিয়ভাবে (build script আছে) |

## 6. ঝুঁকি আর প্রতিকার

| ঝুঁকি | প্রতিকার |
|---|---|
| Process আরও ভারী হয়ে যাবে | profile; startup-এ বেশিরভাগ ধাপ ঐচ্ছিক; প্রতিটা phase-এ Shortly দিয়ে "কতবার approve করতে হলো" মাপা |
| Migration-এ approval বা trace ভাঙবে | ID/hash path-নিরপেক্ষ; `--dry-run`; migrate-এর পর lint বাধ্যতামূলক; আলাদা test |
| Engine (এক file, ~5400 লাইন) সামলানো কঠিন | Phase A-তে ভেতরে module ভাগ (types, paths, lint, status, hooks), বাইরে এখনো এক file হিসেবে ship |
| Agent নতুন গঠন বুঝবে না | A-শেষে ছোট eval; `stratum context` দিয়ে agent-কে ঠিক file দেওয়া |
| Enterprise feature কেউ ব্যবহার করবে না | Phase E pilot-এর ফল দেখে D/F-এর অগ্রাধিকার বদলানো |

## 7. Dipta-র সিদ্ধান্ত দরকার (আমার সুপারিশ সহ)

| # | প্রশ্ন | সুপারিশ |
|---|---|---|
| 1 | Component docs কোথায়? | দুটোই support; default কেন্দ্রীয় `docs/domains/…` |
| 2 | Hierarchy কতটা গভীর? | domain → component → module (domain ঐচ্ছিক ছোট project-এ) |
| 3 | UX আর architecture পাশাপাশি? | হ্যাঁ, ধাপ 7 আর 8 একসাথে, contract দুটোর মিলনবিন্দু |
| 4 | পুরনো layout থাকবে? | হ্যাঁ; নতুন installation-এ default `scoped`, পুরনোতে `by-type` + migrate command |
| 5 | "service" না "component"? | component (kind দিয়ে service, app, pipeline...) |
| 6 | Profile-এর নাম আর সংখ্যা | startup, standard, enterprise, regulated |
| 7 | Tier-0 auto-approve চালু থাকবে? | শুধু `standard`+ profile-এ, config দিয়ে, default বন্ধ |
| 8 | Eval-এ কোন tool? | Claude Code আর Codex প্রথমে, তারপর Command Code, Puku |

## 8. এখনই যা বদলাবে না

AGENTS.md-ভিত্তিক contract, human-only approval (terminal/PR comment), hash-বাঁধা approval log, scope check,
validator ≠ implementer, git hook + CI backstop, tool integrations - এগুলো ভিত্তি, অপরিবর্তিত থাকবে।

## 9. Shaping আর decision depth (Revision 2)

Dipta-র চাহিদা: বড় idea থেকে এখন কী বানাব তা আলোচনা করে বেছে নেওয়া; implementation-এর আগেই সব সিদ্ধান্ত, তাদের সংযোগ
আর পরিবর্তনের প্রভাব জানা; document আর code দুটোই test-driven; প্রতিটা প্রশ্নে agent-এর বিশ্লেষণ আর সুপারিশ;
vision পুরোপুরি বোঝার জন্য scenario আর প্রশ্ন, আর পুরো চিন্তার রেকর্ড।

### 9.1 বড় vision → horizon → এখনকার scope

- Vision-এ **horizon**: `now`, `next`, `later`, `someday`। User মিশিয়ে বললেও agent প্রতিটা অংশ একটা horizon-এ রাখে।
- **Capability map**: বড় idea ভেঙে capability-র তালিকা, প্রতিটার `horizon`, `depends_on`, আনুমানিক effort, ঝুঁকি।
- **Scoping session** (skill `stratum-shape`): agent map দেখিয়ে সুপারিশ করে কোনগুলো `now`; user বেছে নেয়;
  বাছাই হয় release plan (`RPL`)। বাকিগুলো হারায় না, `later` হিসেবে থাকে।
- **Design for later, build for now**: `now`-এর ADR-কে লিখতে হবে কোন `later` capability-কে সে আটকাবে না
  (যেমন আজকের session model যেন পরে SAML/passkey যোগ করতে দেয়)। Lint দেখাবে কোন `later` capability-র কথা কোনো ADR ভাবেনি।
- নতুন command: `stratum map` (capability map, horizon অনুযায়ী), `stratum shape` (scoping-এর সারাংশ)।

উদাহরণ - "Facebook-level authentication":

| Capability | Horizon | নির্ভর করে |
|---|---|---|
| Sign up, sign in (email + password) | now | - |
| Password reset | now | sign in, email delivery |
| MFA (TOTP, SMS fallback) | now | sign in |
| OIDC login (Google, Facebook) | now | sign in, account linking |
| Session ও device management | next | sign in |
| Passkeys / WebAuthn | next | MFA-র credential model |
| Risk-based login, bot defence | later | sign-in events, rate limiting |
| Enterprise SSO (SAML, SCIM) | later | account linking, org model |
| Account recovery without email | someday | identity verification |

Dipta "now" বাছলে বাকি সব `later`-এ থাকে, কিন্তু ADR লিখবে: "credential model passkey-বান্ধব", "account linking
SAML-এর জন্য প্রস্তুত"।

### 9.2 Implementation-এর আগে সব সিদ্ধান্ত (decision completeness)

- **Decision register** প্রতি scope-এ: প্রতিটা ADR-এর `depends_on` আর `constrains`; সিদ্ধান্তগুলোর graph।
- **Assumption register** (`ASM`): প্রতিটা অনুমান আলাদা document; কোন সিদ্ধান্ত কোন অনুমানের উপর দাঁড়িয়ে। অনুমান ভুল প্রমাণ হলে
  কী কী আবার ভাবতে হবে তা engine দেখায়।
- **What-if impact**: `stratum impact --what-if FR-0003` - এটা বদলালে কোন document, component, contract, test, release
  প্রভাবিত হবে, কোন approval বাতিল হবে, কোন team-কে জানাতে হবে।
- **Readiness review** (`RDY`): Build-এ ঢোকার আগে প্রতিটা slice-এর জন্য এক document - সব সিদ্ধান্ত, খোলা ঝুঁকি, অনুমান,
  test plan; মানুষের approval ছাড়া Build gate খোলে না।
- **Decision completeness gate**: slice-এ খোলা প্রশ্ন, `TBD`, সিদ্ধান্তহীন option বা অনিশ্চিত অনুমান থাকলে gate বন্ধ।
- **যা আগে জানা সম্ভব নয়**: work kind `spike` - সময়-বাঁধা পরীক্ষা, যার ফল production code নয়, একটা সিদ্ধান্ত।
  অজানা জিনিস লুকানো থাকে না, নাম নিয়ে থাকে।

### 9.3 Test-driven: document test + code test

Implementation-এর আগে চারটা round, পরে তিনটা:

| Round | কখন | কী | কে |
|---|---|---|---|
| R1 Doc lint | প্রতিটা document | সম্পূর্ণতা, measurable NFR, Given/When/Then, **ambiguity lint** ("fast", "secure", "etc", "TBD", "hoyto", "mone hoy") | engine |
| R2 Critic review | propose-এর আগে | পরস্পরবিরোধী সিদ্ধান্ত, বাদ পড়া edge case, ঝুঁকি | critic subagent |
| R3 Scenario walkthrough | slice-এর design শেষে | 9.5-এর scenario-গুলো design দিয়ে "চালিয়ে" দেখা: প্রতিটার উত্তর কোন FR/ADR দেয়? | validator subagent |
| R4 Test-first | Build-এর আগে | test plan + acceptance test লেখা, **ব্যর্থ অবস্থায়** (red), মানুষ approve করে | implementer লেখে, validator যাচাই |
| R5 Code test | implementation | unit + acceptance test সবুজ, প্রতিটা AC-র test | CI |
| R6 Integration | ধাপ ১২ | contract test, cross-component flow | CI + validator |
| R7 NFR test | release-এর আগে | load, security, accessibility | CI |

- নতুন validation kind: `doc-review`, `walkthrough`, `test-first`।
- **Test-first gate**: work item `in-progress` হতে পারবে না যতক্ষণ না প্রতিটা AC-র জন্য ব্যর্থ test commit হয়েছে।
- Scenario → acceptance criterion → test: একই ID দিয়ে বাঁধা, তাই "এই scenario কোন test প্রমাণ করে" সবসময় দেখা যায়।

### 9.4 প্রশ্ন মানে decision brief

Agent কখনো খালি প্রশ্ন করবে না। প্রতিটা সিদ্ধান্তমূলক প্রশ্ন:

```markdown
## Question
Password reset-এর link কতক্ষণ বৈধ থাকবে?

## Why it matters
বেশি সময় = account takeover ঝুঁকি; কম সময় = ধীর email-এ user আটকে যায় (বাংলাদেশে SMS/email দেরি হয়)।

## Options
| Option | সুবিধা | অসুবিধা | পরে প্রভাব |
|---|---|---|---|
| A. 15 মিনিট | ঝুঁকি কম | ধীর email-এ ব্যর্থ | - |
| B. 60 মিনিট, এক-বার-ব্যবহার, নতুন link এলে পুরনো বাতিল | ভারসাম্য | একটু জটিল | passkey recovery-তেও একই নিয়ম চলবে |
| C. 24 ঘণ্টা | সহজ | ঝুঁকি বেশি, compliance-এ আপত্তি | - |

## Recommendation
B (confidence: high) - OWASP-এর নির্দেশনার সাথে মেলে, ধীর delivery সামলায়।

## Answer
B - dipta, 2026-12-11. (অন্য option বাছলে কারণটা এখানে লেখা থাকবে)
```

- Question template আর skill বদলাবে; lint: সিদ্ধান্তমূলক প্রশ্নে option বা recommendation না থাকলে সতর্কতা।
- যে tool-এ প্রশ্নের UI আছে (যেমন Claude Code), সেখানে option-গুলো বাছাইয়ের বোতাম হিসেবে দেখাবে; সুপারিশ প্রথমে।
- উত্তর সরাসরি ADR বা FR-এর business rule-এ যায়, প্রশ্নটা trace হিসেবে থাকে।

### 9.5 Vision পুরোপুরি বোঝা: scenario + চিন্তার রেকর্ড

- **Elicitation** (skill `stratum-elicit`): প্রতিটা vision topic-এর জন্য agent scenario তৈরি করে, সাত ধরনের:
  স্বাভাবিক পথ, edge case, ব্যর্থতা, অপব্যবহার/আক্রমণ, scale, আইন/নিয়ম, ভবিষ্যৎ horizon।
  Auth-এর উদাহরণ: "ফোন হারিয়ে গেছে, MFA চালু", "credential stuffing আক্রমণ", "SMS ৫ মিনিট দেরিতে আসে",
  "একই email-এ Google আর password দুটো account", "এক বছর পর enterprise customer SAML চাইবে"।
- প্রতিটা scenario থেকে decision brief (9.4); উত্তর থেকে requirement বা সিদ্ধান্ত।
- **Playback**: vision propose করার আগে agent নিজের ভাষায় পুরোটা আবার বলে - "আমি যা বুঝেছি" - user ঠিক করে দেয়।
  এটা বাধ্যতামূলক ধাপ; ভুল বোঝাবুঝি এখানেই ধরা পড়ে।
- **Elicitation record** (`ELC`): প্রতি topic-এ একটা document - কোন scenario ভাবা হয়েছে, কোন প্রশ্ন, কী উত্তর,
  কোন বিকল্প বাদ গেছে আর কেন, playback-এ কী শুধরানো হয়েছে। পরে কেউ জানতে চাইলে "এই vision কীভাবে, কী ভেবে নেওয়া
  হয়েছিল" - এখানে পাওয়া যাবে।
- Coverage: STATUS-এ দেখাবে কোন vision topic-এর elicitation হয়নি, কোন scenario-র এখনো উত্তর বা test নেই।

### 9.6 Phase S - কাজের তালিকা

| কাজ | Engine | Skill / template |
|---|---|---|
| Horizon, capability map, `stratum map`, `stratum shape` | vision/CAP field, map view, lint (later capability ADR-এ উল্লেখ নেই) | `stratum-shape` |
| Elicitation, playback, `ELC` | নতুন type, coverage | `stratum-elicit`, vision skill বদল |
| Decision brief | question template, lint | সব skill-এ প্রশ্ন করার নিয়ম |
| Decision/assumption register, `ASM`, what-if impact | graph, `impact --what-if` | `stratum-decision` বদল |
| Readiness review `RDY`, completeness gate, `spike` kind | gate, kind | `stratum-planning` বদল |
| Doc test rounds R1-R4, ambiguity lint (EN + BN), test-first gate | lint, validation kind, gate | `stratum-validate`, critic, validator বদল |

**গ্রহণযোগ্যতা:** "Facebook-level auth" উদাহরণ (Shortly-র পাশে দ্বিতীয় উদাহরণ) - বড় vision থেকে capability map,
scoping-এ ৫টা `now` capability, প্রতিটার elicitation record, decision brief সহ প্রশ্ন, readiness review, ব্যর্থ
acceptance test, তারপর implementation আর সবুজ test। `stratum impact --what-if` দিয়ে একটা পরিবর্তনের প্রভাব দেখানো।

### 9.7 ঝুঁকি

| ঝুঁকি | প্রতিকার |
|---|---|
| "সব আগে ঠিক করা" কাজকে অনেক ধীর করবে | শুধু `now` horizon পুরো গভীরতায়; `later` শুধু runway নিয়ম; profile অনুযায়ী round কমানো |
| ১০০% সিদ্ধান্ত বাস্তবে অসম্ভব | `spike` আর assumption register: অজানাকে নাম দিয়ে রাখা, লুকিয়ে নয় |
| প্রশ্নের বন্যায় user ক্লান্ত | একবারে ৩-৫টা প্রশ্ন, গুরুত্ব অনুযায়ী; সহজগুলোতে সুপারিশ মেনে নেওয়ার এক-ক্লিক বিকল্প |
| Agent-এর সুপারিশে user অন্ধভাবে রাজি হবে | প্রতিটা সুপারিশে confidence আর "কেন অন্যটা নয়"; critic round আলাদা subagent দিয়ে |

### 9.8 নতুন সিদ্ধান্ত (Section 7-এর পরে)

| # | প্রশ্ন | সুপারিশ |
|---|---|---|
| 9 | Horizon-এর নাম | now / next / later / someday |
| 10 | Test-first gate সব profile-এ? | standard+ এ বাধ্যতামূলক, startup-এ সতর্কতা |
| 11 | Playback বাধ্যতামূলক? | হ্যাঁ, vision আর প্রতিটা বড় capability-তে |
| 12 | Ambiguity lint-এ বাংলা শব্দ? | হ্যাঁ ("hoyto", "mone hoy", "moto", "etc" ...), config-এ বাড়ানো যাবে |
