---
name: stratum-change
description: Change approved documents safely - impact analysis across the traceability graph, a change request with alternatives and rollout, re-approval of affected documents, superseding ADRs. Use when an approved vision, requirement, NFR, ADR, service, SLO or task must change, or when "stratum change" is requested.
---

# Change requests

Approved documents are frozen: editing them makes their approval stale and lint fails. This skill is
the only legitimate path to change them.

## Procedure
1. **Impact**: `stratum impact <ID>` for every document you intend to change. Note which downstream
   documents need re-approval and which code areas are affected (`stratum owner`).
2. **Change request**: `stratum new change "<what changes>" --affects ID1,ID2 --traces <cause: Q/WI/ANA ids>`.
   Fill motivation (what happened, what new information), proposed change (current → proposed table),
   impact (paste the impact output; migration, schedule, cost, risk), alternatives (including no
   change), and rollout order.
3. `stratum check CR-x` → `proposed` → decision brief → the human approves the CR.
4. **Apply**:
   - FR/NFR/service/SLO/task: edit the document according to the approved CR, then `proposed` and re-approval.
     The CR can be listed in a work item's `packet` so everything is approved together.
   - ADR: never edit. Write a new ADR tracing the CR. After its approval the human runs `stratum supersede OLD NEW`.
   - Vision/goal: same as FR. Expect wide impact, and review downstream gates.
5. Update downstream documents flagged "RE-APPROVAL NEEDED", re-run validations for affected tasks, and
   update foundation memory facts whose sources changed.
6. When everything is approved again: CR `status: implemented`.
