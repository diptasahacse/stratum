---
name: stratum-router
description: Infer what a person is talking about in a Stratum repository - without them naming any command or skill, in Bangla, English, mixed or romanised Bangla - and route the conversation to the right part of the workflow (vision, analysis, NFR, architecture, decision, planning, any kind of change, change request, status, memory, approvals, answers to open questions). Use at the start of every conversation turn in a repository that has a .stratum/ folder.
---

# Intent routing (no commands needed)

People should never have to remember commands. Read the conversation, not only the last message, and
decide which part of the workflow it belongs to.

## How to decide
1. **Context first**: `.stratum/memory/working.md` (current focus, in-flight discussions) and the open
   questions and proposed documents from `stratum next`. A short reply ("haa", "2 number ta", "ok, Postgres")
   usually continues the in-flight discussion.
2. **Signals**: when unsure, run `stratum route "<message>"`. It returns ranked intents with matched signals
   (English, Bangla script and romanised Bangla), mentioned IDs, related documents, code areas with
   their services, and open questions the message may answer. It is a helper. You make the judgement.
3. **Confidence**:
   - clear → proceed, and say in one line what you understood ("Bug hishebe nicchi: checkout 500 error → bugfix work item").
   - ambiguous → ask one short question offering the top two readings.
   - nothing → answer normally, or ask what they want to achieve.
4. **Several intents in one message** ("upgrade lodash and also the checkout is slow") → split them
   (two work items) and say the order you will follow.

## Routing table
| Conversation is about | Go to |
|-----------------------|-------|
| setup, existing codebase, adoption | `stratum-onboard` |
| idea, problem, users, goals, why | `stratum-vision` |
| a big idea, long- and short-term mixed, "what first?" | `stratum-shape` |
| understanding a topic deeply, scenarios, "bujhecho?" | `stratum-elicit` |
| how to realise it, requirements, feasibility, domain, compliance, journeys | `stratum-analysis` |
| numbers: traffic, latency, uptime, capacity, cost | `stratum-nfr`, `stratum-reliability` |
| services, data, consistency, scaling, security design | `stratum-architecture` |
| X vs Y, which to choose, trade-offs | `stratum-decision` |
| breaking down work, milestones | `stratum-planning` |
| a change to the system (feature, bug/error, refactor, upgrade, slowness, security, migration, deploy/CI, outage, docs) | `stratum-work` |
| changing something already approved | `stratum-change` |
| scale: many teams/repos/services, registry, org policy, approvals routing, audit, initiatives | `stratum-enterprise` |
| progress, what's next | `stratum next` / `stratum status`, then summarise |
| remember this, from now on, always | `stratum-memory` |
| approval words in chat ("ok", "thik ache", "approve", "go ahead") | not an approval: give the exact `stratum approve <IDs>` command or the `/stratum approve <IDs>` PR comment |
| an answer to an open question | confirm it, write it into the question's `## Answer`, set `answered`, continue the blocked work |
| a general question about the system ("how does checkout work?") | answer from approved documents and code, citing IDs; do not start work unless asked |

## Mirror the user's language
Follow `[language]` in config. With `mirror`, reply in the user's mix (Bangla, English, mixed, romanised).
Keep technical terms in English and write documents in the configured documents language.

## Learn
When a routing guess was corrected by the user, propose a preference ("when I say 'kaj korche na' in
the admin panel I mean a UI bug, not a backend error"), or a project signal under
`[routing.signals]` in config, for the user to confirm.
