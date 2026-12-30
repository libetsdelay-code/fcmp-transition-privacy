# Large-sample `reference_block` / `G` measurement and batch decomposition

**Date:** 2026-12-28
**Node:** stressnet tip `3,156,608`, `v0.19.0.0-beta.3.1`
**Window:** heights `3,105,500–3,107,000` (1,501 blocks); complete block
coverage for `G`/shared-`R` grouping inside the window.
**Sample:** 35,267 FCMP++ transactions in 1,178 non-empty blocks; all have
`n_tree_layers = 5`.

> **Correction (2026-12-30):** the original “broadcast spread” wording is
> really **mempool/mining spread**: txs sharing `R` may be independent txs built at
> the same public tip and waiting through slow blocks/full mempool/fee queue.
> Actor attribution is unverified; “batch” means a shared-anchor homogeneous
> cluster. See `15-actor-mempool-caveat.md`.

## G distribution

`G = T - reference_block`. min 1, max 92, mean 8.30, median 1;
p90 = 32, p95 = 63, p99 = 85.

| G | txs | share |
|---:|---:|---:|
| 1 | 22,866 | 64.84% |
| 2 | 5,419 | 15.37% |
| 3–13 | 2,061 | 5.84% |
| >13 | 4,921 | 13.95% |

The earlier 893-tx sample in `01-reference-block-linkability.md` had the same
shape (median 1, long tail) but undercounted the large clusters.

## Decomposition: initial anchor lag vs broadcast/mempool spread

Group txs by exact `reference_block` `R` (1,044 distinct anchors). For each
shared-`R` cluster define:

- `minG = min(T) - R` — anchor staleness at the **first** mined tx;
- `span = max(T) - min(T)` — how many blocks the cluster's txs were mined
  across (broadcast/mempool spread while reusing one snapshot);
- for a tx, `G = minG + (T - min(T))`.

| cluster `minG` | clusters | txs |
|---:|---:|---:|
| 1 | 903 | 34,110 |
| 2 | 131 | 1,096 |
| >2 | 10 | 61 |

G>2 source breakdown:

| source | txs | share |
|---|---:|---:|
| G ≤ 2 | 28,285 | 80.20% |
| G > 2, `minG = 1` cluster (mempool/mining spread) | 6,847 | 19.41% |
| G > 2, `minG = 2` cluster | 74 | 0.21% |
| G > 2, `minG > 2` cluster (stale anchor at first mine) | 61 | 0.17% |

So **initial anchor staleness >2 blocks is only 61 txs (0.17%)** in this
window. Almost all of the large-`G` tail is not a wallet syncing far behind
tip: it is a shared snapshot reused by a batch while its txs are mined over
many subsequent blocks. Chain data alone cannot split sync lag from mempool
dwell for G=1/2 singletons; the cluster decomposition does isolate the batch
spread.

## Largest shared-`R` clusters

| R | txs | blocks | T range | span | G range | shapes | notes |
|---:|---:|---:|---|---:|---|---|---|
| 3,105,584 | 4,096 | 90 | 3,105,585–3,105,676 | 91 | 1–92 | all 2-in/16-out | extra_len 525, unlock 0; fees 830,175 (3,699) / 3,320,700 (397) |
| 3,106,033 | 2,062 | 77 | 3,106,034–3,106,110 | 76 | 1–77 | 2/16 (1,390), 8/16 (624), 16/16 (48) | extra_len 525, unlock 0 |
| 3,106,267 | 239 | 18 | 3,106,268–3,106,288 | 20 | 1–21 | 8/16 (174), 2/2 (53), 64/16 (10) | extra_len 525/44, unlock 0 |

- The three long-span (`minG=1`, `span>=10`, `n>=10`) clusters contain
  **6,397 txs = 18.1%** of the window; the top two contain 6,158 = 17.5%.
- The largest cluster alone links **4,096 txs = 11.6%** of the window, with
  identical shape, `extra_len`, and unlock time; the earlier 893-tx sample saw
  only 96 txs for this `R`, so the full cluster is ~42x larger.
- Same-block tip bursts are separate: 136 clusters with `n>=10` and
  `nblocks=1` contain 4,471 txs; their `R = T-1` is the public tip anchor and
  is not evidence of a stale/offline batch.
- Blocks are not single-anchor: 1,178 blocks have mean 1.79 distinct `R`
  (median 2, max 4); 799 blocks have ≥2 distinct anchors. Shared-`R` grouping
  recovers coherent batches, but a shared anchor does not "stand out" as rare
  on this stressnet (actor attribution unverified).

## Reading

- The mechanism is **build-time snapshot reuse**, not necessarily a wallet
  lagging behind tip: the top batches start with `G=1` (fresh tip anchor) and
  then reuse that same `R` for 90/77/18 blocks, producing the long `G` tail.
- Shared `R` still groups the cluster exactly: one anchor recovers thousands of
  transactions with uniform shape/fee/extra fields. Combined with slow
  blocks/full mempool/fee ordering, this does not prove a single actor; the
  linkability strength scales with cluster size and reuse duration.
- Caveats: single stressnet window with spam-like traffic (actor attribution unverified); all
  FCMP++ txs, no independent wallet implementations; no actor-identity claim.
  Mainnet mixed traffic may have different batch prevalence and anchor
  diversity.

## Full post-fork collection (2026-12-29)

Collected all FCMP++ transactions in heights `3,102,820–3,156,607`:
**762,381 txs** across **8,590 blocks** (tx `T` range `3,102,820–3,154,719`;
all `n_tree_layers=5`).

- Shapes: 1-in/2-out 558,618 (73.3%), 2-in/2-out 177,420 (23.3%),
  2-in/16-out 15,398 (2.0%), 1-in/16-out 7,785, 8-in/16-out 1,226,
  128-in/16-out 1,219.
- `G`: min 1, max **2,010**, mean 4.88, median 2; p90=9, p95=14, p99=31,
  p99.9=315. `G=1` 48.5%, `G=2` 19.6%.
- 8,188 distinct anchors. Decomposition:
  - `G<=2`: 518,954 txs (68.07%);
  - `G>2` from `minG=1` mempool/mining spread: 169,476 (22.23%);
  - `G>2` from `minG=2`: 41,446 (5.44%);
  - `G>2` from `minG>2` (initially stale anchor): 32,505 (**4.26%**).
  - 420 clusters have `minG>2`; 7,768 have `minG<=2`.
  - 251 long-span (`span>=10`, `n>=10`, `minG=1`) clusters cover **277,610
    txs (36.41%)**.
- Top clusters are early 1-in/2-out spam batches:
  - `R=3,103,723`: 11,004 txs, 27 blocks, span 40, all 1-in/2-out;
  - `R=3,103,828`: 7,161 txs, 16 blocks;
  - `R=3,103,659`: 6,979 txs, 6 blocks;
  - the earlier `R=3,105,584` 2-in/16-out cluster (4,096 txs) is 9th.
- 8,590 blocks have mean 2.17 distinct anchors (median 2, max 56); 6,695
  blocks have >=2 anchors.

The full chain confirms the mechanism and adds the early-spam regime: large
1-in/2-out batches dominate the top clusters, while `R=3,105,584` remains the
largest 2-in/16-out batch. The full-dataset mitigation replay is in
`11-anchor-policy-mitigation.md`.

## Files

- `results/g_dist_large.csv.gz` — 35,267-tx raw rows
- `results/g_dist_full.csv.gz` — 762,381-tx raw rows
- `results/g_clusters_large.csv`, `results/g_clusters_full.csv` — per-`R` cluster summaries
- `results/g_large_summary.json`, `results/g_full_summary.json` — aggregate counts/top clusters
- `results/g_dist.csv` — earlier 893-tx sample
- `scripts/collect_g_large.py` — RPC collector for a block window
- `scripts/analyze_g_large.py`, `scripts/analyze_g_decomp.py` — G/cluster analysis
- `notes/11-anchor-policy-mitigation.md` — mitigation replay on this dataset
