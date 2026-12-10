# Technology selection criteria

Use the criteria that matter for the decision, weight them with the user, and score each option with evidence.

| Criterion | Questions | Evidence |
|-----------|-----------|----------|
| Fit to drivers | Does it meet the NFR numbers (latency, throughput, consistency, durability)? | benchmarks in conditions like ours, vendor docs, prior incidents |
| Team capability | Can the team build and operate it now? Hiring market? | skills inventory, training cost |
| Operability | Managed offering? Backup/restore, upgrades, observability, failure modes? | runbooks, provider SLA |
| Scalability path | How does it scale to the 3-year estimate? Known ceilings? | reference architectures, published limits |
| Ecosystem and maturity | Release cadence, community, long-term support, security record | release history, CVE history, adoption |
| Cost | Licence + infrastructure + people over 3 years; cost per unit at scale | pricing calculators, TCO table |
| Lock-in and portability | Exit cost, open standards, data export | migration estimate |
| Security and compliance | Certifications, encryption, data residency, audit logging | compliance docs |
| Licence | Compatible with our distribution model? | licence text, legal policy |
| Consistency with existing stack | Does it add a new category we must operate? | current ADRs, `foundation.md` |

Rules:
- Use a prototype or spike (a work item) when a decisive criterion cannot be scored from evidence.
- Never score from popularity or memory alone. Cite evidence, or mark the score "unverified" and ask.
- New package categories in code also need the dependency policy (`stratum deps check`).
