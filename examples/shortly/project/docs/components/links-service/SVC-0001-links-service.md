---
id: SVC-0001
type: component
kind: service
name: links-service
domain: 
title: "Links service"
status: approved
version: 1.0.0
owner: dipta
traces: [CAP-0001, ADR-0001]
criticality: -
code_paths: [src/shortly/**]
summary: Creates and resolves short links
proposed_at: 2026-12-11
---

# Links service

## Responsibility
Create short codes and resolve them (FR-0001, FR-0002).

## Owned data
`links(code PRIMARY KEY, url)` in SQLite.

## Interfaces
`POST /links {url} -> {code}`, `GET /{code} -> 302 | 404`.

## Dependencies
None.

## Consistency model
Single writer, strongly consistent.

## Scaling
Vertical only (ADR-0001).

## Failure modes
Disk full -> creation fails with 503; redirects keep working.

## Observability
Request log with latency; alert when p95 > 50 ms (NFR-0001).
