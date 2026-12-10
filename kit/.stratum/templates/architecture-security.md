---
id: {{id}}
type: architecture
kind: security
title: "{{title}}"
status: draft
version: 1.0.0
owner: {{owner}}
traces: {{traces}}
summary: "{{security posture in one line}}"
---

# {{title}}

## Purpose

{{Security and privacy architecture that satisfies the security, privacy and compliance NFRs.}}

## Assets

| Asset | Classification | Owner | Impact if compromised |
|-------|----------------|-------|-----------------------|
| {{customer PII}} | {{confidential}} | {{SVC}} | {{regulatory fine, trust}} |

## Trust boundaries

{{Diagram or list: internet ↔ edge ↔ services ↔ data stores ↔ third parties.}}

## Threat model

<!-- STRIDE per trust boundary or per key flow. -->
| # | Flow / component | STRIDE | Threat | Likelihood | Impact | Control | Status |
|---|------------------|--------|--------|------------|--------|---------|--------|
| 1 | {{login}} | Spoofing | {{credential stuffing}} | {{high}} | {{high}} | {{rate limit + MFA + breached-password check}} | {{planned}} |

## Controls

| Area | Control |
|------|---------|
| Authentication | {{OIDC, MFA, session policy}} |
| Authorization | {{RBAC/ABAC, policy engine, service-to-service mTLS}} |
| Secrets | {{secret manager, rotation}} |
| Encryption | {{in transit TLS 1.2+, at rest KMS, field-level for PII}} |
| Input / output | {{validation, output encoding, SSRF protection}} |
| Supply chain | {{SBOM, dependency scanning, signed builds}} |
| Detection | {{audit logs, SIEM, anomaly alerts}} |

## Privacy

{{Data minimisation, consent, retention, subject-rights flows, data residency.}}

## Discussion log
