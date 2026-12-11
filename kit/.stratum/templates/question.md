---
id: {{id}}
type: question
title: "{{title}}"
status: open
owner: {{owner}}
asked_to: {{who can answer}}
decision: true
traces: {{traces}}
blocks: {{blocks}}
summary: "{{the question in one line}}"
---

# {{title}}

## Question

{{The exact question, answerable by the person asked.}}

## Context

{{Why it matters, what depends on it, and what was found so far.}}

## Why it matters

{{What depends on the answer; what goes wrong with a poor choice.}}

## Options

<!-- Never ask an empty question: 2-4 options with trade-offs and the impact on later horizons. -->

| Option | Pros | Cons | Later impact |
|---|---|---|---|
| A. {{...}} | {{...}} | {{...}} | {{...}} |
| B. {{...}} | {{...}} | {{...}} | {{...}} |

## Recommendation

{{Option X}} (confidence: {{high|medium|low}}) - {{why, and why not the others}}.

## Answer

<!-- Filled when answered: the chosen option, who chose it, the date, and the reason if it differs from the
     recommendation. Then set status: answered and carry the decision into the ADR/FR it affects. -->
