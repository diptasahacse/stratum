# Capacity estimation (back of the envelope)

Show inputs, formulas and results for launch, 1 year and 3 years. Round generously and state headroom.

## Inputs (each with a source ID)
- MAU, DAU (DAU/MAU ratio if only MAU is known: ask, typical consumer apps 10-50%)
- Actions per DAU per day, split into reads and writes
- Peak-to-average ratio (ask; daily peaks are often 2-5x, sale events 10-100x)
- Average payload / object size; retention; replication factor
- Regions and their share of traffic

## Formulas
| Quantity | Formula |
|----------|---------|
| average QPS | DAU × actions/day ÷ 86,400 |
| peak QPS | average × peak ratio |
| storage/day | writes/day × object size |
| total storage | storage/day × retention days × replication factor (+ indexes ~20-30%) |
| egress | read QPS × response size |
| cache (hot set) | ~20% of daily read volume (80/20 rule), adjust to measured hit ratio |
| servers (rough) | peak QPS ÷ QPS per instance (from a benchmark, never assumed) × (1 + headroom) |

Useful constants: 1 day ≈ 86,400 s ≈ 10⁵ s; 1 M requests/day ≈ 12 QPS average; 1 KB × 1 B = 1 TB.

## What the numbers imply (to discuss, not to decide)
- < ~1k write QPS and < ~1 TB: a single primary relational database with replicas is usually enough.
- Higher write rates or data volume: partitioning/sharding, a wide-column store, or a log-based design.
- Read-heavy with a hot set: a cache tier and a CDN for static/media content.
- Bursty writes: a queue to absorb peaks.
- Global users with latency targets: multi-region reads, careful choice of write topology.

Every implication goes to the architect as a decision with options. Capacity analysis never picks the technology.
