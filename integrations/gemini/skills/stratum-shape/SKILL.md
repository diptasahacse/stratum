---
name: stratum-shape
description: Turn a big, mixed idea into a capability map with horizons (now / next / later / someday), dependencies and risks, and agree with the user what to build first; record it as capabilities with horizons and a release plan. Use when the user describes a large ambition ("Facebook-level auth", "full marketplace"), mixes long-term and short-term wishes, or asks what to build first.
---

# Shape: from a big idea to what we build now

Role: **product-strategist** (`.stratum/agents/product-strategist.md`). The user decides; you analyse and recommend.

## 1. Listen for horizons
Users mix "one day" and "tomorrow" in one breath. While they talk, sort every wish into a horizon:
`now` (next release), `next` (the release after), `later` (planned, not scheduled), `someday` (recorded only).
Never drop a wish: an unbuilt idea is a `someday` capability, not a forgotten sentence.

## 2. Build the capability map
Break the idea into capabilities (things the business can do), each with:
- horizon (your proposal), `depends_on` (other capabilities), rough effort (S/M/L), main risk;
- the industry baseline: what a mature product in this space has (e.g. for "Facebook-level auth":
  sign up/in, password reset, MFA, OIDC, session & device management, passkeys, risk-based login,
  bot defence, enterprise SSO/SCIM, account recovery, audit trail).
Show it as one table, sorted by horizon. `stratum map` renders the recorded version.

## 3. Recommend the first slice (decision brief)
Propose which capabilities are `now`, with reasons: user value, dependencies (a `now` item must not depend
on a `later` one), risk, effort. Offer 2-3 alternative slices with their trade-offs, mark your recommendation
and your confidence. Ask at most 3-5 questions per round.

## 4. Record
1. `stratum new capability "<name>" --traces GOAL-xxxx --horizon now|next|later|someday` for every capability;
   set `depends_on: [CAP-...]`.
2. `stratum new release-plan "Release 1" --traces <now capabilities>`: in scope, out of scope (with horizons),
   sequencing.
3. Runway: for each `next`/`later` capability, the architecture must say what today's design must not block.
   When you write ADRs later, trace those capabilities or list them in `runway:` (lint RUNWAY reminds you).
4. `stratum check` → `stratum propose` → one summary for the human → `stratum approve` (by the human).

## 5. Then go deep on `now` only
Full elicitation (`stratum-elicit`), requirements, decisions and tests only for `now`. `later` items get a
one-paragraph description and their runway constraints - nothing more, until they move to `now`.

## Done when
Every wish has a horizon, `stratum map` shows the agreed `now` slice with no `now -> later` dependency,
the release plan is approved, and every `next`/`later` capability has runway (or a question about it).
