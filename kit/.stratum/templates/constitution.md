---
id: {{id}}
type: constitution
title: "{{title}}"
status: draft
version: 1.0.0
owner: {{owner}}
traces: []
summary: "Non-negotiable rules for how this project is specified, decided and built."
---

# {{title}}

<!-- The constitution is the first document a human approves. Agents read it every session.
     Keep it short and specific. Edit the defaults below to match your organisation. -->

## Principles

1. Documents in `docs/` are the source of truth. Code is derived from approved documents.
2. Nothing is guessed. Missing information becomes a question, and dependent work stops.
3. Agents propose. Humans decide and approve.
4. Every document traces to the documents that justify it.
5. Approved documents change only through change requests.
6. Process is proportional to risk (tiers 0-3, see `.stratum/WORKFLOW.md`).
7. Security, privacy and operability are designed in from the analysis layer, not added later.

## Approval policy

| Document | Approver(s) |
|----------|-------------|
| Vision, goals, personas | {{product owner name/role}} |
| Requirements and NFRs | {{product owner}} + {{tech lead}} |
| Architecture, ADRs, services, SLOs | {{architect / architecture board}} |
| Tasks | {{tech lead}} |
| Change requests | the approver of the most senior affected document |

## Agent boundaries

- Agents never approve, reject or supersede documents, and never edit `.stratum/approvals.jsonl`.
- Agents never write code outside an approved task's `scope`.
- Agents never invent numbers (traffic, latency, budgets, dates). They ask.
- The implementer and the validator of a task are different agents or contexts. Use a different model when possible.
- Agents may create drafts, open questions, propose memory updates and run every non-human-only CLI command.

## Engineering standards

<!-- Languages, frameworks, coding conventions, testing policy, branching strategy, review rules.
     Link to existing standards instead of copying them. -->
- {{e.g. All services expose OpenAPI/AsyncAPI contracts before implementation}}
- {{e.g. Test-first: acceptance criteria become automated tests}}

## Compliance and security baseline

- {{e.g. GDPR / PCI-DSS / local data-protection law that applies}}
- {{e.g. Secrets only in the secret manager; no PII in logs}}

## Discussion log

<!-- Date - who - what was decided about the constitution itself. -->
