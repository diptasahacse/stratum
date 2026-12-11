---
id: FR-0002
type: requirement
title: "Redirect a short link"
status: approved
version: 1.0.0
owner: dipta
priority: must
traces: [CAP-0001]
horizon: now
summary: Open a code, land on the product
proposed_at: 2026-12-11
---

# Redirect a short link

## Description
As a buyer, I want the short link to open the shop's product page, so that I can buy.

## Acceptance criteria
1. **Given** an existing code **when** it is opened **then** the visitor is redirected (HTTP 302) to the original URL.
2. **Given** an unknown code **when** it is opened **then** an HTTP 404 page is shown.
