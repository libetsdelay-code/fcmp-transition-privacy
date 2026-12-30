# Anchor-policy mitigation replay

**Date:** 2026-12-28
**Data:** 35,267-tx stressnet window from `09-large-g-measurement.md`
(heights `3,105,500–3,107,000`, complete block coverage).
**Question:** which wallet-level `reference_block` policy breaks the shared-anchor
cluster linkage, and what does each policy cost?

> **Correction (2026-12-30):** the `reanchor_broadcast` replay uses `R'=T-1`,
> which assumes zero mempool dwell/immediate inclusion. Under congestion,
> independent txs still share the public tip and can wait many blocks; the
> 0% result is an **idealized upper bound**, not a validated per-tx fix.
> Per-tx tree refresh/proof rebuild is expensive and is **not** a default
> recommendation; target batch/offline workflows with capped reuse/session
> refresh. Actor attribution is unverified. See `15-actor-mempool-caveat.md`.

## Policies

| policy | anchor rule |
|---|---|
| `status_quo` | actual `R` (wallet2 cached tree tip) |
| `reanchor_broadcast` | `R' = T - 1` per tx (fresh tip at broadcast/mine block) |
| `jitter_W` | `R' = T - 1 - U{0..W-1}`, independent per tx; 20 seeds; `W = 2,5,10,20,50` |
| `cap_reuse_K` | split each original shared-`R` cluster into chunks of ≤K txs, each chunk gets a distinct anchor (`K = 100,250,500,1000`) |

Metrics: total distinct anchors; largest shared-anchor cluster; largest
**cross-block** cluster (`span >= 1`); fraction of txs in clusters `n>=10` that
span blocks; fraction in long-span clusters (`span >= 10`); fragmentation of
the three largest original batches (`R = 3,105,584 / 3,106,033 / 3,106,267`).

## Results

| policy | anchors | largest cluster | largest cross-block | txs in cross-block `n>=10` | txs in long-span `n>=10` | top batch anchors / largest fragment |
|---|---:|---:|---:|---:|---:|---|
| `status_quo` | 1,044 | 4,096 | 4,096 | 83.5% | 18.1% | 1 / 4,096 |
| `reanchor_broadcast` | 1,178 | 323 | **0** | **0.0%** | **0.0%** | 90 / 205 |
| `jitter_2` (mean) | 1,243.6 | 182.6 | 182.6 | 89.8% | 0.0% | 93 / 166.6 |
| `jitter_5` (mean) | 1,276.2 | 129.1 | 129.1 | 98.2% | 0.0% | 96 / 108.1 |
| `jitter_10` (mean) | 1,296.8 | 86.5 | 86.5 | 98.9% | 0.0% | 101 / 81.2 |
| `jitter_20` (mean) | 1,315.9 | 77.0 | 77.0 | 99.0% | 97.9% | 111 / 74.0 |
| `jitter_50` (mean) | 1,371.2 | 65.3 | 65.3 | 98.5% | 98.3% | 140 / 61.4 |
| `cap_reuse_100` | 1,126 | 100 | 100 | 77.1% | 0.0% | 41 / 100 |
| `cap_reuse_250` | 1,068 | 250 | 250 | 83.2% | 4.2% | 17 / 250 |
| `cap_reuse_500` | 1,056 | 500 | 500 | 83.2% | 12.0% | 9 / 500 |
| `cap_reuse_1000` | 1,050 | 1,000 | 1,000 | 83.2% | 17.7% | 5 / 1,000 |

Jitter worst-case over 20 seeds: largest cluster 193 (W=2), 144 (W=5), 100
(W=10), 87 (W=20), 73 (W=50).

## Reading

- **In this idealized replay, re-anchor at broadcast removes cross-block
  clusters.** It assigns every tx the tip of its mining block (`R'=T-1`), so
  no shared anchor spans blocks. The largest remaining cluster is a same-block
  public-tip cohort (323 txs), shared by all txs in that block. **This assumes
  zero mempool dwell and is an upper bound**, not a validated fix under
  congestion; actor attribution is also unverified.
- **Jitter alone is not a clean fix.** It fragments the 4,096-tx batch into
  ~100 anchors (largest fragment ~81 at W=10), but independent jitter creates
  pervasive cross-block anchor collisions: 98.9% of txs are in cross-block
  clusters `n>=10`, and for W>=20 almost all txs are in long-span clusters.
  The grouping is no longer a deterministic batch, but the anchor is still a
  cross-block linkability surface; a batch tx can share an anchor with many
  unrelated txs (cover) or with other batch fragments. If jitter is considered,
  it should be randomized per wallet/batch and evaluated against mixed mainnet
  traffic, not assumed safe.
- **Capping reuse works proportionally.** Refreshing every K txs caps the
  largest linked chunk at K and splits the top batch into `ceil(4096/K)`
  anchors (41 for K=100), but chunks still span blocks (77% of txs in
  cross-block `n>=10` at K=100) and K>=250 leaves long-span clusters. It is a
  fallback for builders that cannot re-anchor per tx; smaller K is better.
- **Same-block tip bursts are separate.** `R'=T-1` clusters are public-tip
  cohorts (max 323 txs in this window), not evidence of a shared stale batch.

## Candidate mitigation for batch/offline workflows

1. **Do not force per-tx tree refresh/proof rebuild as a universal default.**
   Ordinary hot wallets already have 20 s/90 s refresh defaults, and forcing a
   refresh before every tx is expensive, adds latency, and complicates offline
   signing. The evidence does not establish a benefit for ordinary low-rate
   users.
2. **Target batch/exchange/offline workflows:**
   - cap snapshot reuse at K txs and refresh at batch/session boundaries;
   - for offline/cold signing, provide a fresh snapshot per signing session or
     small capped batch, not one snapshot for a large batch;
   - avoid reusing one snapshot across many blocks.
3. **Treat `R'=T-1` as an idealized upper bound.** It assumes zero mempool
   dwell; under congestion, independent txs still share the public tip and can
   wait many blocks. Evaluate any change with a mempool-aware replay first.
4. **Do not rely on anchor jitter alone.** It fragments the largest cluster but
   creates pervasive cross-block collisions.

## Caveats

- Replay uses mined block `T` as the broadcast-time proxy; actual mempool entry
  times are not available from chain data. `R'=T-1` is an ideal re-anchor, not
  a measurement of a wallet implementation under a full mempool.
- Stressnet has spam-like traffic; **actor attribution is unverified**.
  Same-block public-tip clusters are not independent-actor evidence; shared
  `R` can also come from slow blocks, full mempool, or fee ordering.
- Jitter simulation is independent per tx (20 seeds) and cap chunking is by
  mining order; these are policy models, not measured wallet builds.
- Mainnet mixed traffic and multiple wallet implementations are still needed
  before claiming prevalence.

## Full post-fork replay (762,381 txs)

Re-running the same policies on the full `3,102,820–3,156,607` collection:

| policy | anchors | largest cluster | largest cross-block | txs in cross-block `n>=10` | txs in long-span `n>=10` |
|---|---:|---:|---:|---:|---:|
| `status_quo` | 8,188 | 11,004 | 11,004 | 97.24% | 42.01% |
| `reanchor_broadcast` | 8,590 | 1,361 | **0** | **0.0%** | **0.0%** |
| `jitter_2` (mean) | 8,930.1 | 1,415.8 | 1,415.8 | 96.25% | 0.0% |
| `jitter_5` (mean) | 9,073.6 | 1,435.8 | 1,435.8 | 99.23% | 0.0% |
| `jitter_10` (mean) | 9,211.9 | 1,433.5 | 1,433.5 | 99.60% | 0.0% |
| `jitter_20` (mean) | 9,410.5 | 1,421.6 | 1,421.6 | 99.68% | 98.56% |
| `jitter_50` (mean) | 9,880.1 | 1,377.4 | 1,377.4 | 99.52% | 99.11% |
| `cap_reuse_100` | 13,672 | 100 | 100 | 44.41% | 1.94% |
| `cap_reuse_250` | 10,120 | 250 | 250 | 62.09% | 5.44% |
| `cap_reuse_500` | 8,998 | 500 | 500 | 76.41% | 11.20% |
| `cap_reuse_1000` | 8,468 | 1,000 | 1,000 | 89.14% | 21.60% |

The largest full-chain batch is `R=3,103,723` (11,004 txs, 27 blocks, all
1-in/2-out); the top early 1-in/2-out clusters dominate. Re-anchor at broadcast
still eliminates every cross-block shared-`R` cluster; the largest remaining
same-block public-tip cohort is 1,361 txs (early-spam block), and the top
1-in/2-out batch splits into 27 block cohorts (largest 1,031 txs). Jitter
again creates pervasive cross-block collisions; cap reuse K=100 caps the
largest linked chunk at 100. Conclusions and wallet guidance are unchanged.

## Files

- `scripts/mitigation_replay.py` — replay implementation
- `results/mitigation_replay.csv` — 35k-window aggregate policy results
- `results/mitigation_replay_jitter_trials.csv` — 20 jitter trials per W (35k)
- `results/mitigation_replay_summary.json` — 35k aggregate with trial spread
- `results/mitigation_full.csv`, `results/mitigation_full_summary.json`,
  `results/mitigation_full_trials.csv` — full 762k-tx replay
