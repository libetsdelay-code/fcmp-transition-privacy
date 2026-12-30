# Live stressnet wallet experiment: `reference_block` sharing and refresh

**Date:** 2026-12-28
**Node:** `seraphis-migration/monero` `v0.19.0.0-beta.3.1`, stressnet (`--testnet`),
synced at height `3,156,607` (later mined to `3,156,608`).
**Wallet:** `monero-wallet-rpc` (wallet2), test wallet `fcmp_test`, 22 outputs /
13.2 stressnet XMR. Transactions were built with `do_not_relay: true` and
`get_tx_hex: true`; `reference_block` was parsed from the serialized
transaction (FCMP++ `rctSigPrunable`).

## Results

| Condition | Transactions | `reference_block` |
|---|---|---|
| auto_refresh disabled, manual refresh | 3 sequential `transfer` calls | all `3,156,606` |
| batch build | `transfer_split` 20 destinations -> 2 txs (16-out, 6-out) | both `3,156,606` |
| auto_refresh 20 s enabled | 2 sequential `transfer` calls | both `3,156,606` |
| after mining one block (height 3,156,608) + wallet refresh | 2 sequential `transfer` calls | both `3,156,607` |

- Sequential and batch transactions built between refreshes share the exact
  same `reference_block`.
- A batch build (`transfer_split` 20 destinations) produced two transactions
  with different output counts (16 and 6) but the same anchor.
- After a new block was mined and the wallet refreshed, the anchor advanced by
  one block (`3,156,606 -> 3,156,607`) and subsequent transactions shared the
  new anchor.
- The wallet's synced tree tip is `n_tree_synced_blocks - 1`
  (`tx_builder.cpp:1133-1136`); this live run confirms the behavior the
  simulation models.

## Scope / caveats

- Only the official wallet2 implementation (`monero-wallet-rpc` / `monero-wallet-cli`)
  currently supports the FCMP++ beta stressnet. No independent third-party
  FCMP++ wallet implementation was available to test live. The 20 s / 90 s
  refresh defaults are simulated in `02-wallet-refresh-behavior.md`; on the
  live static chain the anchor only changes when a new block is mined and the
  wallet refreshes.
- Stressnet chain activity is spam-like; actor attribution is unverified; these results
  demonstrate the mechanism, not prevalence.

Raw outputs: `results/wallet_refresh_live_results.txt`,
`results/wallet_refresh_live_after_block.txt`.
