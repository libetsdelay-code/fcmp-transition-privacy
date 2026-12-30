# Wallet refresh behavior and `reference_block` sharing

**Code reviewed:** `seraphis-migration/monero` `v0.19.0.0-beta.3.1`.
Line numbers drift; spot-check against your own checkout.

## Code facts

- `wallet-rpc` default auto-refresh period: `DEFAULT_AUTO_REFRESH_PERIOD 20`
  seconds (`src/wallet/wallet_rpc_server.cpp:66`). The background thread calls
  `m_wallet->refresh(...)` when the period elapses
  (`wallet_rpc_server.cpp:226-292`).
- `wallet-cli` refresh period: `REFRESH_PERIOD 90` seconds
  (`src/simplewallet/simplewallet.cpp:127`), driven by `check_refresh()`
  (`simplewallet.cpp:9037`).
- The transaction builder anchors to the wallet's cached tree tip:
  `reference_block = tree_cache.n_synced_blocks() - 1`
  (`src/wallet/tx_builder.cpp:1133-1136`).
- `on_transfer` / `on_transfer_split` call `create_transactions_2` without a
  synchronous `refresh` (`wallet_rpc_server.cpp:1261,1330`); `transfer_main`
  in `simplewallet.cpp` also does not call `refresh` before building. The tree
  cache advances on refresh (`wallet2.cpp` tree-sync path).

## What this means

Any transactions a wallet builds between two refreshes share the same
`reference_block` (subject to the one-block offset). Two separate effects:

1. **Anchor staleness for a single transaction.** If a block arrives between
   the last refresh and the build, the cached tip is one block behind the
   current tip, so `G = T - reference_block` is 2 instead of 1. With default
   intervals and 120 s blocks, this is common: in a Poisson-chain simulation,
   `G=1` was 92.06% / `G=2` 7.53% for 20 s refresh, and `G=1` 70.31% / `G=2`
   23.15% for 90 s refresh.
2. **Shared anchor across a batch.** Multiple transactions built inside one
   refresh window share `R` exactly. For a low-rate ordinary user this is rare
   (e.g. at 1 tx/day, the probability two consecutive sends fall inside one
   20 s / 90 s window is ~0.023% / ~0.104%). For batch builders, exchange
   withdrawals, and offline/cold signers it is structural: they build many
   transactions against one snapshot regardless of the refresh interval.

## Simulation

Script: `scripts/wallet_refresh_sim.py` (stdlib). Full output:
`results/wallet_refresh_sim_results.md`.

Model: deterministic or Poisson chain with 120 s mean block time; periodic
refresh at 20 s / 90 s; at a refresh the wallet's synced tip is the current
height; a tx built at time `t` uses `R = H(last_refresh) - 1`, `G = H(t) - R`.
Assumes refresh reaches the tip and ignores mempool dwell.

Single random transaction, Poisson chain:

| refresh | G=1 | G=2 | G=3 | G≥4 |
|---|---:|---:|---:|---:|
| wallet-rpc 20 s | 92.06% | 7.53% | 0.39% | ~0.01% |
| wallet-cli 90 s | 70.31% | 23.15% | 5.43% | 1.12% |

Same-wallet cluster size (deterministic 120 s blocks):

| schedule | 20 s max cluster | 90 s max cluster |
|---|---:|---:|
| 2 txs 5 s apart | 2 | 2 |
| 5 txs 5 s apart | 5 | 5 |
| 5 txs 30 s apart | 3 | 3 |
| 5 txs 120 s apart | 1 | 2 |
| batch 100 txs back-to-back | 100 | 100 |
| offline batch 10 txs same snapshot | 10 | 10 |

## Interpretation

- Default refresh intervals do not by themselves create large clusters for
  ordinary low-rate wallets; the residual risk is concentrated in workflows
  that build multiple transactions from one snapshot (batch withdrawals,
  pre-building, offline signing).
- A single transaction can still reveal the wallet's sync lag via `G` (more
  often under the 90 s CLI interval), but that is a small timing signal, not
  identification.
- Mitigation direction: re-anchor each transaction to a fresh synced tip at
  broadcast time, or select an anchor within a synced window; for offline
  signing, refresh between signing sessions. This does not touch the
  membership proof.

## Open questions

- Multi-wallet stressnet measurements are needed to see how independent
  implementations behave; the current stressnet has spam-like traffic with
  unverified actor attribution.
- Mainnet measurement is only possible after FCMP++ activates.
