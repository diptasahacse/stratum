---
name: stratum-memory
description: Maintain the agent's project memory - foundation facts with sources, the user's confirmed working preferences, the glossary, and the working state handed from one session or AI tool to the next. Use at the end of every session, for "stratum remember", or when the agent notices a recurring preference.
---

# Memory

Memory makes the next session (in any AI tool) start where this one stopped, and lets the agent
adapt to how this user works. Documents in `docs/` always win over memory.

## Files
| File | Content | Rule |
|------|---------|------|
| `.stratum/memory/foundation.md` | stable facts needed in most sessions (product, users, scale, key decisions, conventions) | one fact per bullet, each ends with `[src: ID]` of an **approved** document; lint checks it |
| `.stratum/memory/preferences.md` | how the user/team likes to work | the agent writes under **Proposed** with evidence; only the user moves entries to **Confirmed** |
| `.stratum/memory/working.md` | current focus, in-flight discussions, waiting-on-human, next steps, last session | overwritten every session, under ~60 lines |
| `.stratum/memory/glossary.md` | ubiquitous language | from the approved domain analysis |
| `.stratum/memory/index.md`, `inventory.md` | generated | never hand-edit |

## Learning preferences ("feel what the user wants")
Watch for repeated signals:
- Corrections ("too long", "always show a table", "Bangla te bolo", "use Go, not Node").
- What gets approved quickly, and what gets sent back and why.
- Repeated requests ("also add the cost estimate").
After seeing a pattern twice, propose it: `- 2026-12-11: prefers 3 options with a weighted table - evidence: asked twice for tables - proposed preference: always include a weighted trade-off table`. Ask once: "Should I remember this?"
Apply confirmed preferences without asking again. Preferences never override the constitution or approved documents.

## Being proactive
At the start of a session, compare `stratum next` with `working.md` and propose the most valuable next step.
Point out gaps the user may not see, e.g. "SVC-0003 has no SLO" or "the hotfix postmortem is due tomorrow".

## End of session (always)
1. Rewrite `working.md`: focus, what was decided, what waits on the human (IDs), next 3 steps, and the tool used.
2. Propose new foundation facts from newly approved documents.
3. `stratum lint` and `stratum status`.
