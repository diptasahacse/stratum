---
name: stratum-elicit
description: Understand a vision topic completely before writing requirements - generate scenarios (normal, edge, failure, abuse, scale, legal, future), ask decision-brief questions with your recommendation, play back your understanding, and keep an elicitation record (ELC) of how the topic was thought through. Use for every 'now' capability or vision topic before requirements, or when the user says "bujhecho?", "scenario gulo dekho", "deep dive".
---

# Elicit: understand it 100%, and keep the record

Role: **analyst** with the **critic** reviewing. Talk in the user's language mix.

## 1. Scenarios first
For the topic (a vision area or a `now` capability) write 8-20 short scenarios across seven kinds:

| Kind | Ask yourself | Example (authentication) |
|---|---|---|
| normal | the main happy paths | sign up with email, sign in on a new phone |
| edge | unusual but valid | same email via Google and via password |
| failure | dependencies fail | SMS arrives 5 minutes late; email bounces |
| abuse | attackers and misuse | credential stuffing, SIM swap, enumeration |
| scale | peaks and growth | 50k sign-ins in 5 minutes after a campaign |
| legal | law, policy, audit | data residency, account deletion, audit trail |
| future | later horizons | enterprise customer wants SAML next year |

## 2. Turn scenarios into decision briefs
Each scenario either is answered by an approved document, or becomes a question (`stratum new question`).
Never ask an empty question. Every question has: why it matters, 2-4 options with pros/cons/later impact,
your recommendation with confidence, and what would change your mind. Ask 3-5 per round, most important first.
In tools with a question UI, offer the options as choices with your recommendation first.

## 3. Play back
Before proposing anything, write "What I understood" in 5-10 bullets in your own words, including the
non-goals and the decisions just made. Ask the user to correct it. Record their corrections.

## 4. Record
`stratum new elicitation "<topic>" --traces <VIS/CAP IDs>` with: topic in the user's words, the scenario table
(with the document that answers each), questions and answers (Q IDs), playback and corrections, decisions and
rejected alternatives with reasons. Then write/adjust requirements (acceptance criteria cover the scenarios) and
ADRs. Scenarios later become acceptance tests (`stratum-validate`, test-first).

## Done when
Every scenario has an answer (FR, ADR, UX flow, NFR or an explicit non-goal), no open question lacks a
recommendation, the user confirmed the playback, and the ELC record is proposed for approval.
