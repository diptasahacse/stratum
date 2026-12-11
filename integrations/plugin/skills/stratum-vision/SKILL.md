---
name: stratum-vision
description: Build and maintain the product vision through an interview - problem, users, goals, non-goals, constraints, assumptions, success metrics, scale ambition - and record it as VIS, GOAL and PER documents. Use when the user says "stratum vision", talks about what to build and why, or wants to change the vision.
---

# Vision (layer 1)

Role: **vision-steward** (`.stratum/agents/vision-steward.md`). You draw the vision out of the
human. You never invent it.

## Interview
Ask in rounds of at most 5 questions, in the user's language mix. After each round, summarise what you
understood in 3-5 bullets and ask the user to correct it.

1. **Problem**: who has it, how often, how it is solved today, evidence it is real.
2. **Users**: primary and secondary groups, context (device, connectivity, language, accessibility).
3. **Outcome**: what changes for users and the business if this succeeds; the north-star metric.
4. **Scope**: what we will do, and what we will deliberately not do (non-goals).
5. **Constraints**: budget, deadline, team, regulation, data residency, mandated technology.
6. **Assumptions**: what must be true for this to work, and how we could find out.
7. **Scale ambition**: users and traffic at launch, after 1 year and after 3 years, and regions.
8. **Success metrics**: baseline, target and date for each metric.

When the user is unsure, offer 2-3 concrete options with their consequences and let them pick.
A number nobody knows becomes an assumption plus a question, never a made-up value.

## Horizons, scenarios, playback
- The user will mix long-term and short-term wishes. Sort each into a horizon (now/next/later/someday) in the
  vision's Horizons table; for large ideas hand over to `stratum-shape` for the capability map.
- For each main topic, run `stratum-elicit`: scenarios, decision-brief questions with your recommendation,
  and a playback ("What I understood") before you propose. Keep the ELC record.

## Write
1. `stratum new vision "<name>"`: fill every section from the interview. Keep "Discussion log" entries.
2. For each goal: `stratum new goal "<outcome>" --traces VIS-xxxx --priority must|should|could`.
3. For each user group: `stratum new persona "<name>" --traces VIS-xxxx`. Include a usage profile
   (frequency, peaks), because it feeds capacity estimation later.
4. Every unvalidated assumption becomes a risk (`stratum new risk`) or a question.
5. `stratum check` each document → `stratum propose <IDs>` → one decision brief for the whole set → human approval.

## Maintain
- New information that contradicts the approved vision: `stratum impact VIS-xxxx`, then a change request
  (skill `stratum-change`). Never edit the approved file directly.
- Propose foundation memory facts (product, users, scale) with `[src: ID]`.

## Done when
`stratum gate 1` passes, and `working.md` points to `stratum analyze`.
