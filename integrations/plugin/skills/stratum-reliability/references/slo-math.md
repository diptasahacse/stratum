# SLO arithmetic

## Error budget per window
| SLO | 28 days | 30 days | 1 year |
|-----|---------|---------|--------|
| 99% | 6 h 43 m | 7 h 12 m | 3.65 d |
| 99.5% | 3 h 22 m | 3 h 36 m | 1.83 d |
| 99.9% | 40 m 19 s | 43 m 12 s | 8 h 46 m |
| 99.95% | 20 m 10 s | 21 m 36 s | 4 h 23 m |
| 99.99% | 4 m 2 s | 4 m 19 s | 52 m 34 s |

## Serial dependencies (all must work)
A = A₁ × A₂ × … × Aₙ. Three hard dependencies at 99.9% give 0.999³ ≈ 99.7%.

## Parallel redundancy (any one is enough, independent failures)
A = 1 − (1 − A₁)(1 − A₂). Two independent 99% replicas give 1 − 0.01² = 99.99%. Real failures are
often correlated (same region, same deploy), so be conservative.

## Burn rate
Burn rate = observed error rate ÷ (1 − SLO). A burn rate of 1 uses exactly the budget over the window.
Common multi-window alerts for a 30-day window: 14.4× over 1 h (2% of budget) → page; 6× over 6 h (5%) → page;
1× over 3 d (10%) → ticket.
