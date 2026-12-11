---
id: ELC-0001
type: elicitation
title: "Shortening and redirecting links"
status: approved
version: 1.0.0
owner: dipta
traces: [CAP-0001]
topic: link shortening
summary: Seven scenarios, one decision brief, playback confirmed
proposed_at: 2026-12-11
---

# Shortening and redirecting links

## Topic
"facebook post e link onek boro dekhay, SMS e kete jay" - short links that always work (CAP-0001).

## Scenarios
| # | Kind | Scenario | Answered by |
|---|---|---|---|
| S1 | normal | owner pastes a product URL on a phone, shares the code in SMS | FR-0001 |
| S2 | normal | buyer opens the short link and lands on the product | FR-0002 |
| S3 | edge | buyer types the code; the phone capitalises the first letter | FR-0001 business rule (lowercase alphabet) |
| S4 | failure | the code does not exist (typo) | FR-0002 AC2 (404) |
| S5 | abuse | someone shortens a `javascript:` URL to attack buyers | security NFR |
| S6 | scale | a sale post brings 50 clicks per second | performance NFR |
| S7 | future | owner wants to see clicks per post | CAP-0002 (horizon later) |

## Questions and answers
- Q-0001: do links expire? Recommendation A (never). Answer: A.

## Playback
What I understood: owners need a 7-character code that fits in SMS and reads well aloud; buyers must always land
on the product; only web links; analytics, custom domains and QR codes wait. dipta: "thik, analytics pore."

## Decisions
- Links never expire (Q-0001). Analytics is a later horizon (CAP-0002); today's design must keep a place for click events.
