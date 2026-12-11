---
id: Q-0001
type: question
title: "How long does a short link live?"
status: answered
owner: dipta
asked_to: -
decision: true
traces: []
blocks: [CAP-0001]
summary: Links never expire in v1
---

# How long does a short link live?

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
