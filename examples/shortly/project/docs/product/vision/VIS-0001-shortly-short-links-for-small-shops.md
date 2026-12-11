---
id: VIS-0001
type: vision
title: "Shortly: short links for small shops"
status: approved
version: 1.0.0
owner: dipta
traces: []
summary: Short, trustworthy links for small shops
proposed_at: 2026-12-11
---

# Shortly: short links for small shops

## Problem
Small online shops share long product URLs in Facebook posts and SMS. Long links look untrustworthy, get cut in
SMS, and the owner cannot tell which post brought the buyer.

## Vision statement
A shop owner turns any product link into a short, clean link in seconds, and the link always works.

## Target users
- PER-0001 Shop owner (sells on Facebook and a small website)

## Goals
- GOAL-0001 Share a short link in under 10 seconds

## Horizons
| Horizon | What | Why then |
|---|---|---|
| now | create short links, redirect them | the pain in the Discussion log |
| later | click analytics per link | owners asked "which post brought the buyer" - needs v1 usage first |
| someday | custom domains, QR codes | only if paying shops ask |

## Non-goals
- Custom domains and QR codes in the first release (someday, see Horizons)

## Constraints
- One developer, a 2-week first release, hosting under $10/month

## Assumptions
- Fewer than 10,000 links and 50 redirects/second in the first year (confirmed by the user, see Discussion log)

## Success metrics
- 50 shops create at least 10 links each in the first month

## Discussion log
- Interview with dipta: "facebook post e link onek boro dekhay, SMS e kete jay" - main pain confirmed.
