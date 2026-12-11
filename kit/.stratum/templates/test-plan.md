---
id: {{id}}
type: test-plan
title: "{{title}}"
status: draft
version: 1.0.0
owner: {{owner}}
traces: {{traces}}
summary: "{{how this is proven, in one line}}"
---

# {{title}}

<!-- Round R4 (test-first). Written before code; every acceptance criterion and scenario maps to a test. -->

## Scope

{{What is tested (IDs) and what is not.}}

## Acceptance tests

| AC | Test (file::name) | Type | Status before code |
|---|---|---|---|
| {{FR-xxxx AC1}} | {{tests/test_x.py::test_y}} | unit | failing |

## Scenario coverage

{{Elicitation scenarios (ELC S1..) and the tests that cover them.}}

## Non-functional tests

{{Load, security, accessibility - linked to NFRs.}}

## Test data
