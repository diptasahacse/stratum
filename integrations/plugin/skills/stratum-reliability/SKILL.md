---
name: stratum-reliability
description: Define SLIs, SLOs, SLAs and error-budget policies per service and user journey, check that dependency SLOs support the target, and record RPO/RTO and disaster-recovery decisions. Use for availability, reliability, SLO/SLA/SLI, error budgets, incident readiness or DR questions.
---

# Reliability: SLI, SLO, SLA

- **SLI**: what we measure, a ratio of good events to valid events.
- **SLO**: the internal target for the SLI over a window.
- **SLA**: the external contract, with penalties. Always looser than the SLO (lint checks `sla < objective`).
- **Error budget** = 1 − SLO. It is spent on releases, experiments and incidents.

## Procedure per service (or per critical user journey)
1. Start from the availability/latency NFRs and the journeys that matter most to users.
2. Choose SLIs measured as close to the user as practical (load balancer or gateway, not inside the
   process). Typical: availability (good responses / valid requests), latency (requests faster than X /
   valid), freshness, correctness, durability.
3. `stratum new slo "<service> <sli>" --traces NFR-x,SVC-y`. Set `objective`, `window`, and `sla` if
   there is an external commitment.
4. **Error budget policy**, agreed with product: burn-rate alerts (e.g. 14.4× over 1 h pages someone;
   6× over 6 h opens a ticket) and what happens when the budget is exhausted (feature freeze, reliability work first).
5. **Dependency check**: a service cannot beat its hard dependencies. Use `references/slo-math.md`. If
   the target is impossible, raise a decision: redundancy, async decoupling, a degraded mode, or a lower target.
6. **DR**: RPO/RTO per data set and the region-loss strategy, as an ADR if not already decided.

## Done when
Every approved service has an approved SLO, the dependency math works, and the error budget policy is
agreed. `stratum gate 3` shows no "has no approved SLO" items.
