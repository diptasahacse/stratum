# Quality attribute checklist

For each category: the questions to ask, and the shape of a good target.

## Performance
- Which operations are latency-critical? At what load? Measured where (client, edge, service)?
- Target: "p99 ≤ 300 ms and p50 ≤ 80 ms for POST /checkouts at 5,000 RPS, measured at the gateway, 5-min windows".

## Scalability
- Growth curve from the capacity analysis; burst events; tenants with skewed load (hot keys).
- Target: "handles 3× launch peak with p99 within +20%; scales out within 5 minutes".

## Availability
- Per capability (checkout ≠ recommendations). Planned maintenance allowed? Dependencies' availability?
- Target: "99.95% of valid checkout requests succeed per rolling 28 days". Becomes an SLO.

## Reliability and disaster recovery
- Durability, RPO (max data loss), RTO (max downtime), region loss scenario, backup restore tests.
- Target: "RPO ≤ 1 min, RTO ≤ 30 min for orders; quarterly restore drill".

## Security
- Assets and their classification, authN/authZ model, threat model, standards (OWASP ASVS level), secrets.
- Target: "ASVS L2 for public APIs; critical vulns fixed within 7 days".

## Privacy
- Personal data collected, legal basis, retention, subject-rights handling time, data residency.

## Observability
- What must be detectable, and how fast? Golden signals per service; trace propagation; audit logs.

## Maintainability
- Deploy frequency, lead time, change failure rate, test coverage floor, dependency/layering rules.

## Cost
- Budget ceiling, unit economics (cost per order / per active user), cost alerts.

## Compliance
- Named regulations (e.g. GDPR, PCI-DSS, local data-protection law) and the audit evidence each needs.

## Others (allowed categories)
usability, accessibility (e.g. WCAG 2.2 AA), portability, interoperability, data-retention,
disaster-recovery, capacity, localization (languages, scripts such as Bangla, currencies, time zones).
