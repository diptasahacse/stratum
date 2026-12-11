---
id: {{id}}
type: release
title: "{{title}}"
status: draft
version: 1.0.0
owner: {{owner}}
traces: {{traces}}
version_tag: {{v1.2.3}}
environments: [staging, production]
summary: "{{what goes live, in one line}}"
---

# {{title}}

<!-- Stage 13. A controlled rollout with a rollback plan. -->

## Contents

{{Work items and changes included (IDs).}}

## Rollout

{{Stages (e.g. 5% -> 25% -> 100%), watch metrics, go/no-go.}}

## Migrations

{{Data/schema migrations, order, reversibility.}}

## Feature flags

| Flag | Default | Remove by |
|---|---|---|

## Rollback plan

{{Exact steps and the signal that triggers them.}}
