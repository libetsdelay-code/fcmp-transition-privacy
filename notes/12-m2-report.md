# M2 report: wallet refresh, anchor behavior, and mitigation

**Date:** 2026-12-30
**Scope:** second milestone report: wallet refresh-interval and anchor-selection
analysis, live stressnet wallet2 behavior, large-sample `reference_block`/`G`
measurements, mitigation replay, and wallet guidance.

> **Correction (2026-12-30):** actor attribution is not confirmed; shared `R`
> can come from independent txs built at the same public tip or waiting through
> slow blocks/full mempool/fee queue. “Broadcast spread” is **mempool/mining
> spread**. The `R'=T-1` replay is an idealized zero-dwell upper bound; per-tx
> refresh/rebuild is not a default recommendation. See
> `15-actor-mempool-caveat.md`.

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
- **Batch/offline workflows.** The residual risk is structural for workflows
  that build many txs against one cached snapshot regardless of refresh
  interval. Live wallet2 experiment: sequential `transfer` calls and
  `transfer_split` built between refreshes all shared
  `reference_block=3,156,606`; after a block and refresh, they moved to
  `3,156,607`.
- **Measured stressnet clusters.** In the full post-fork collection (762,381
  FCMP txs, 8,590 blocks), the largest shared anchor `R=3,103,723` links
  **11,004 txs over 27 blocks** (all 1-in/2-out). Actor attribution is
  unverified: shared `R` can also arise from independent txs built at the same
  public tip and waiting through slow blocks/full mempool/fee ordering. 4.26%
  of txs start with an anchor >2 blocks stale; 22.2% have `G>2` from
  mempool/mining spread.
- **Mitigation replay (idealized).** Under `R'=T-1` (zero mempool dwell),
  cross-block clusters drop from 97.2% to **0%**; largest remaining same-block
  public-tip cohort is 1,361 txs. This is an upper bound, not a validated fix
  under congestion. Jitter fragments the largest cluster but creates pervasive
  cross-block collisions (96–99.7% of txs); capping reuse at K txs caps the
  largest linked chunk at K.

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
  the stressnet this can produce large shared-`R` clusters (up to 11,004 txs in
  the full dataset), though shared `R` can also come from independent txs/shared
  public tip/mempool dwell; actor attribution is unverified.
- **Prevalence is not measurable on the current stressnet:** it has spam-like
  traffic with unverified actor attribution and only wallet2; mainnet
  mixed-traffic measurement is needed after FCMP++ activation.

## 3. Mitigation design and wallet guidance

Detailed replay: `11-anchor-policy-mitigation.md`; full 762k-tx results in
`results/mitigation_full.csv`. **These are candidate mitigations for
batch/offline workflows, not a validated per-tx default.**

1. **Do not force per-tx tree refresh/proof rebuild as a universal default.**
   Ordinary hot wallets already refresh at 20 s/90 s; per-tx refresh is
   expensive, adds latency, and complicates offline signing. The evidence does
   not establish a benefit for ordinary low-rate users.
2. **Target batch/exchange/offline workflows:** cap snapshot reuse at K txs and
   refresh at batch/session boundaries; avoid reusing one snapshot across many
   blocks. K=100 caps the largest linked chunk at 100 in replay.
3. **Treat the `R'=T-1` replay as an idealized upper bound.** It assumes zero
   mempool dwell; under congestion, independent txs still share the public tip
   and can wait many blocks. A mempool-aware replay is needed before any wallet
   change.
4. **Do not rely on anchor jitter alone.** It fragments the largest cluster but
   creates pervasive cross-block collisions (96–99.7% of txs in cross-block
   `n>=10` clusters).
5. **Offline/cold signing:** provide a fresh synced snapshot per signing
   session or small capped batch, not one snapshot for a large batch. Re-anchor
   changes must happen before proof generation (or the proof must be rebuilt).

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

- Stressnet, beta; spam-like traffic with **actor attribution unverified**; no
  independent-actor prevalence claim. Shared `R` can also come from slow
  blocks, full mempool, or fee ordering.
- Only the official wallet2 implementation is available on the beta stressnet;
  no third-party FCMP++ wallet could be tested live.
- Replay uses mined block `T` as the broadcast-time proxy; actual mempool entry
  times are not available from chain data. `R'=T-1` assumes zero mempool dwell
  and is an idealized upper bound, not a realistic validation.
- Mainnet FCMP++ is not live; mainnet mixed-traffic and wallet diversity remain
  future work.

## License

Text: CC BY 4.0. Code: MIT.
