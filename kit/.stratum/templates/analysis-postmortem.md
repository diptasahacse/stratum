---
id: {{id}}
type: analysis
kind: postmortem
title: "{{title}}"
status: draft
version: 1.0.0
owner: {{owner}}
traces: {{traces}}
summary: "{{impact and root cause in one line}}"
---

# {{title}}

<!-- Blameless postmortem. Facts, not blame. Every action item becomes a work item, CR, NFR/SLO change or risk. -->

## Question

What happened, why, and what do we change so it cannot happen the same way again?

## Findings

{{Summary in 3-5 sentences.}}

## Timeline

| Time (UTC) | Event |
|------------|-------|
| {{...}} | {{detected / mitigated / resolved}} |

## Impact

{{Users affected, duration, error budget consumed (SLO-xxxx), revenue, data.}}

## Root cause

{{Technical root cause and the process/design gaps that allowed it.}}

## Contributing factors

- {{...}}

## What went well

- {{...}}

## Action items

| Action | Type (WI/CR/NFR/SLO/RISK) | ID | Owner | Due |
|--------|---------------------------|----|-------|-----|
| {{...}} | {{...}} | {{...}} | {{...}} | {{...}} |

## Recommendation

{{The most important change, and which documents (ADR/NFR/SLO) must be updated through a CR.}}
