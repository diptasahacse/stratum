# Consistency, availability and CAP/PACELC per data set

Decide consistency per data set and operation, never "for the system".

## Vocabulary
- **Linearizable / strong**: every read sees the latest committed write. Needed for money, inventory
  reservation, unique constraints, and authorization changes that must take effect now.
- **Sequential / causal**: order is preserved per user or causal chain (e.g. "read your own writes").
  Good for user-generated content and settings.
- **Eventual**: replicas converge; reads may be stale. Good for counters, feeds, search indexes,
  analytics and recommendations.
- **CAP**: during a network partition, a replicated store must choose between Consistency (reject or
  block some operations) and Availability (accept and reconcile later).
- **PACELC**: Else (no partition), choose between Latency and Consistency. Synchronous cross-region
  replication buys consistency with latency.

## Questions per data set
1. What breaks if a read is stale by 1 s? By 1 min? (money lost, oversell, confusing UI, nothing)
2. What breaks if a write is lost? (RPO)
3. Who writes it? One region or many? One service only (it must be one owner)?
4. Is there an invariant across entities (balance ≥ 0, stock ≥ 0, unique username)?
5. Can conflicting writes be merged automatically (sets, counters) or not (balances)?

## Mechanisms
| Need | Mechanisms |
|------|-----------|
| Strong within one service | single-leader relational DB, serializable/snapshot isolation, row locks, optimistic concurrency (version column) |
| Strong across regions | consensus-based stores (Raft/Paxos: e.g. Spanner-like, CockroachDB-like, etcd), at a latency cost |
| Cross-service consistency | saga (orchestrated or choreographed) with compensations; transactional **outbox** + idempotent consumers; no distributed 2PC by default |
| Exactly-once effect | idempotency keys at the API, dedup tables at consumers, natural keys |
| Read-your-writes | session stickiness to the leader, version tokens, read from leader after write |
| Eventual with merge | CRDTs, last-writer-wins (only if losing writes is acceptable), counters with periodic reconciliation |
| Fast reads of slow data | CQRS read models, caches with explicit TTL and invalidation strategy |

## Matrix row example
| Data / operation | Consistency | Partition (CAP) | Else (PACELC) | Mechanism | Why |
|---|---|---|---|---|---|
| payment capture | linearizable | C | C | single-leader DB + idempotency key + outbox | never double-charge |
| cart contents | read-your-writes | A | L | per-user partition, leader reads after write | stale cart confuses users, loss is tolerable |
| product view count | eventual | A | L | async counter, hourly merge | approximate is fine |
