# M2 report: wallet refresh, anchor behavior, and mitigation

**Date:** 2026-12-30
**Scope:** second milestone report: wallet refresh-interval and anchor-selection
analysis, live stressnet wallet2 behavior, large-sample `reference_block`/`G`
measurements, mitigation replay, and wallet guidance.

## Summary

- **Code path.** `wallet-rpc` auto-refreshes every 20 s, `wallet-cli` every
  90 s; the transaction builder anchors to the cached tree tip:
  `reference_block = tree_cache.n_synced_blocks() - 1`
  (`src/wallet/tx_builder.cpp:1133-1136`). A transaction build does not force a
  synchronous refresh, so transactions built between refreshes share the exact
  same anchor.
- **Ordinary low-rate users.** Simulation: default intervals alone rarely
  cluster low-rate sends (at 1 tx/day, two consecutive sends inside one 20 s /
  90 s refresh window is ~0.023% / ~0.104%). Single-tx `G=1` is 92.06% / 70.31%
  for 20 s / 90 s refresh.
- **Batch/offline workflows.** The residual risk is structural: batch
  withdrawals, pre-building, exchange sends, and offline/cold signing build
  multiple txs against one cached snapshot regardless of refresh interval. Live
  wallet2 experiment: sequential `transfer` calls and `transfer_split` built
  between refreshes all shared `reference_block=3,156,606`; after a block and
  refresh, they all moved to `3,156,607`.
- **Measured stressnet clusters.** In the full post-fork collection (762,381
  FCMP txs, 8,590 blocks), the largest shared anchor `R=3,103,723` links
  **11,004 txs over 27 blocks** (all 1-in/2-out early spam); the largest
  2-in/16-out batch `R=3,105,584` links **4,096 txs over 90 blocks**. 4.26% of
  txs start with an anchor >2 blocks stale; 22.2% have `G>2` from batch
  broadcast spread.
- **Mitigation replay.** Re-anchoring each tx to the current synced tip at
  broadcast (`R'=T-1`) eliminates cross-block shared-`R` clusters: **0%** vs
  **97.2%** status quo in the full dataset. The largest remaining same-block
  public-tip cohort is 1,361 txs; the top 2-in/16-out batch splits into 90 block
  cohorts (largest 205). Anchor jitter fragments the largest batch but creates
  pervasive cross-block collisions (96–99.7% of txs); it is not a clean fix
  alone. Capping reuse at K txs caps the largest linked chunk at K.

## 1. Wallet refresh and anchor-selection analysis

Detailed code references, simulation, and live results:

- `02-wallet-refresh-behavior.md`
- `06-stressnet-wallet-live-experiment.md`

Key simulation results (`scripts/wallet_refresh_sim.py`, Poisson 120 s blocks):

| refresh interval | single-tx G=1 | G=2 | G=3 | G>=4 |
|---|---:|---:|---:|---:|
| wallet-rpc 20 s | 92.06% | 7.53% | 0.39% | ~0.01% |
| wallet-cli 90 s | 70.31% | 23.15% | 5.43% | 1.12% |

Deterministic 120 s blocks: a batch of 100 back-to-back txs or 10 offline txs
from one snapshot stays in one cluster for either refresh interval; ordinary
low-rate sequential sends usually do not share a window.

## 2. Answer to the #512 residual question

*Do default refresh intervals cluster ordinary users, and under which
workflows?*

- **No for ordinary low-rate sequential sends:** the chance of two sends
  falling in one refresh window is tiny; the main effect is a small single-tx
  sync-lag signal in `G` (more common with the 90 s CLI default).
- **Yes for batch/offline/exchange workflows:** multiple txs built against one
  cached snapshot share `R` exactly, independent of the refresh interval. On
  the single-actor stressnet this is what produces the large shared-`R`
  clusters (up to 11,004 txs in the full dataset).
- **Prevalence is not measurable on the current stressnet:** it is dominated
  by the spam/stress tool and has only wallet2; mainnet mixed-traffic
  measurement is needed after FCMP++ activation.

## 3. Mitigation design and wallet guidance

Detailed replay: `11-anchor-policy-mitigation.md`; full 762k-tx results in
`results/mitigation_full.csv`.

1. **Primary mitigation: re-anchor each transaction to the current synced tip
   at broadcast time** (or refresh the tree cache before building/broadcasting
   each tx). This is already the behavior of a tip-tracking hot wallet for
   single sends; extend it to batch and offline/cold-signing workflows. In
   replay it removes all cross-block shared-`R` clusters (0% vs 97.2% status
   quo) and does not shrink the nominal anonymity set.
2. **If per-tx re-anchor is not possible: cap batch reuse** (refresh every K
   txs, small K). K=100 caps the largest linked chunk at 100 in replay; K=1000
   leaves larger long-span clusters.
3. **Do not rely on anchor jitter alone.** Jitter fragments the largest batch
   into ~90–140 anchors, but independent jitter creates pervasive cross-block
   collisions (96–99.7% of txs in cross-block `n>=10` clusters). Evaluate any
   randomized scheme against mixed mainnet traffic first.
4. **Offline/cold signing:** have the online side provide a fresh synced
   snapshot per tx (or a small capped batch) rather than one snapshot for a
   large batch. Re-anchoring at broadcast can be done by the online side without
   touching the membership proof.

## 4. Evidence and tooling

- `notes/01-reference-block-linkability.md` — initial G/batch finding
- `notes/02-wallet-refresh-behavior.md` — code path + refresh simulation
- `notes/06-stressnet-wallet-live-experiment.md` — live wallet2 experiment
- `notes/09-large-g-measurement.md` — 35k-window + 762k full post-fork G data
- `notes/11-anchor-policy-mitigation.md` — anchor-policy replay + guidance
- `notes/13-wallet2-mitigation-proposal.md` — concrete wallet2 code-path mitigation proposal
- `scripts/wallet_refresh_sim.py`, `scripts/collect_g_large.py`,
  `scripts/analyze_g_large.py`, `scripts/analyze_g_decomp.py`,
  `scripts/mitigation_replay.py`
- `results/g_dist_full.csv.gz`, `results/g_clusters_full.csv`,
  `results/g_full_summary.json`, `results/mitigation_full*.csv/json`
- Public updates: `seraphis-migration/monero#512` comments on large-sample G,
  mitigation replay, and full-chain collection.

## Caveats

- Stressnet, beta; dominated by one spam/stress tool; no independent-actor
  prevalence claim.
- Only the official wallet2 implementation is available on the beta stressnet;
  no third-party FCMP++ wallet could be tested live.
- Replay uses mined block `T` as the broadcast-time proxy; actual mempool entry
  times are not available from chain data.
- Mainnet FCMP++ is not live; mainnet mixed-traffic and wallet diversity remain
  future work.

## License

Text: CC BY 4.0. Code: MIT.
