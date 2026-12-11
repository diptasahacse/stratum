---
id: WI-0002
type: work
kind: bugfix
title: "Uppercase short codes return 404"
status: done
tier: 1
version: 1.0.0
owner: dipta
assignee: implementer-agent
severity: medium
traces: [FR-0002]
packet: []
scope: [src/shortly/**, tests/**]
branch: bugfix/WI-0002-uppercase-short-codes-return-404
pr:
summary: Codes typed in uppercase must still redirect
---

# Uppercase short codes return 404

## Request
customer bolche link e boro hater letter dile 404 ashche

## Reproduction
1. Create a link: code `abcd234`. 2. Open `/ABCD234` (phones auto-capitalise). 3. HTTP 404.

## Root cause
`resolve()` compares codes case-sensitively, but codes only ever contain lowercase letters (FR-0001 business rule).

## Fix approach
Normalise the code to lowercase in `resolve()`. Add a regression test that fails before the fix.

## Acceptance criteria
1. **Given** code `abcd234` exists **when** `/ABCD234` is opened **then** the visitor is redirected (FR-0002 AC1).
