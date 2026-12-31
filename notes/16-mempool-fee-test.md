# Mempool / fee / slow-block test of the shared-anchor finding

**Date:** 2026-12-30
**Question:** are large shared-`R` clusters and large `G` explained by slow
blocks, full mempool, or fee ordering (nahuhh feedback), or do they survive as
build-snapshot reuse?

**Data:** full 762,381-tx stressnet collection (`results/g_dist_full.csv.gz`)
plus 53,788 block headers (`results/blocks_full.csv`).

## Block context

- Block interval: median **82 s**, p90 283 s, p95 373 s, p99 589 s.
- `num_txes`: median 0, p90 13, p95 36, p99 313. Stressnet has many empty
  blocks and a small number of very full blocks.

## Fee vs `G`

Fee percentile is computed within the same block and shape `(nin,nout)`
(fallback to block if <5 same-shape txs).

| G bin | txs | median fee | mean fee percentile | median fee/IO |
|---|---:|---:|---:|---:|
| 1 | 369,880 | 681,975 | 0.898 | 191,250 |
| 2 | 149,074 | 681,975 | 0.928 | 191,250 |
| 3–13 | 202,524 | 9,180,000 | 0.966 | 3,060,000 |
| 14+ | 40,903 | 9,180,000 | 0.974 | 3,060,000 |

Higher-`G` txs do **not** have lower fee percentile or lower fee/IO; they are
higher-fee. This does not support a simple “low-fee txs stuck behind higher-fee
txs” explanation for the global `G` tail.

## Cluster-level congestion

| cluster group | clusters | txs | median span | mean fee pct | mean delta fee pct (later−early) | mean block interval | mean slow95 fraction | mean full95 fraction |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| n>=1000 | 179 | 349,364 | 12 | 0.913 | +0.027 | 157.1 s | 0.075 | 0.904 |
| span>=10, n>=10 | 319 | 320,268 | 33 | 0.914 | +0.0003 | 142.1 s | 0.074 | 0.778 |
| template-like, n>=10 | 4,582 | 685,318 | 1 | 0.975 | +0.008 | 132.6 s | 0.053 | 0.368 |
| mixed, n>=10 | 1,465 | 66,161 | 1 | 0.909 | +0.118 | 135.3 s | 0.056 | 0.276 |
| all n>=10 | 6,047 | 751,479 | 1 | 0.959 | +0.035 | 133.2 s | 0.054 | 0.345 |

Correlations across clusters `n>=10`:

- span vs mean block interval: **-0.009**
- span vs fraction slow95 blocks: **-0.001**
- span vs fraction full95 blocks: **-0.019**
- span vs mean fee percentile: **-0.264** (weak negative)
- span vs delta fee percentile: **-0.048**

There is no positive correlation between cluster span and slow/full blocks;
later-mined txs do not have systematically lower fee percentile than early
ones (mean delta is positive).

## Top clusters

- `R=3,103,723` (11,004 txs, 1-in/2-out, span 40):
  - single fee value (`fee_unique=1`), fee percentile 1.0 throughout;
  - blocks mean 1,247 txs, **100% full95**; mean interval 127.6 s, slow95 2.5%;
  - template-like: shape/extra homogeneous.
  - These are extremely full blocks with equal top fee; capacity/equal-fee
    spillover could contribute to the span, and actor attribution is
    unverified. Cannot separate one tool vs many equal-fee spam tools.
- `R=3,103,828` (7,161 txs, 1-in/2-out, span 20):
  - single fee, fee percentile 1.0; blocks mean 1,360 txs, 100% full95.
- `R=3,105,584` (4,096 txs, 2-in/16-out, span 91):
  - `fee_unique=2` (top fee 90.3%), mean fee percentile 0.915; early 0.858 →
    later 0.915 (delta **+0.057**);
  - blocks mean 44.6 txs, full95 fraction 0.451, mean interval 152.6 s,
    slow95 0.099.
  - Mostly **not full**, high-fee, same shape/extra; not explained by slow
    blocks or low-fee queue. This looks like snapshot reuse across 90 blocks,
    though still not proof of one actor.
- Top 15 clusters are all template-like; the 1-in/2-out ones have one fee
  value and fee percentile 1.0.

## Reading

- **Simple fee-queue / slow-block explanation is not supported globally:**
  high-G txs are higher-fee, spans are uncorrelated with slow/full blocks, and
  later txs are not lower fee.
- **Equal-fee capacity spillover remains possible for the early 1-in/2-out
  clusters:** they sit in extremely full blocks with identical fee and could be
  many equal-fee spam tools; actor attribution stays unverified.
- **The 2-in/16-out `R=3,105,584` cluster is not explained by congestion:**
  blocks are mostly not full and fees are high/equal-ish; this is stronger
  evidence for build-snapshot reuse, not proof of one actor.
- Chain data still lacks mempool arrival times; this test narrows but does not
  eliminate the ambiguity. Mitigation replay `R'=T-1` remains an idealized
  zero-dwell upper bound; per-tx refresh is still not a default recommendation.

## Files

- `scripts/mempool_fee_test.py` — analysis
- `results/mempool_fee_test.json` — aggregate results
- `results/cluster_fee_stats.csv` — per-`R` cluster fee/congestion stats
- `results/blocks_full.csv` — block height/timestamp/num_txes

## Correction (2026-12-31): "full95" does not mean full

`full95` marks blocks at or above the 95th percentile of transaction COUNT,
which here is only 36 transactions; the busiest blocks held about 1,300. It is
a "busier than usual" flag, not a measure of block weight or capacity. The
`full95` columns and the span-vs-`full95` correlation therefore cannot rule
congestion in or out. The blocks around `R=3,103,723` and `R=3,103,828` do sit
near a constant 1,333-1,361 transactions, which is consistent with a capacity
limit. The arrival-rate test in `notes/20-steady-release-test.md` replaces
this argument.
