# Wallet2 mitigation proposal: fresh tree anchor per transaction

**Date:** 2026-12-30
**Target:** `seraphis-migration/monero` `v0.19.0.0-beta.3.1` (wallet2)
**Related:** `notes/02-wallet-refresh-behavior.md`, `notes/06-stressnet-wallet-live-experiment.md`, `notes/11-anchor-policy-mitigation.md`, `notes/12-m2-report.md`

## Problem

`tx_builder.cpp:1136` anchors an FCMP++ transaction to the wallet's cached
tree tip:

```cpp
const uint64_t reference_block = n_tree_synced_blocks - 1;
```

`wallet-rpc` (`wallet_rpc_server.cpp:1261` `on_transfer`,
`wallet_rpc_server.cpp:1330` `on_transfer_split`) and `wallet-cli`
(`simplewallet.cpp:6383` `transfer_main`) call `create_transactions_2`
without forcing a tree sync first. Transactions built between refreshes share
the exact same `reference_block`.

On the stressnet, one shared anchor links up to 11,004 txs over 27 blocks
(1-in/2-out early spam) and the largest 2-in/16-out batch links 4,096 txs over
90 blocks (`notes/09`). Replaying anchor policies shows that assigning every
tx its current tip (`R' = T-1`) eliminates all cross-block shared-`R` clusters
(`0%` vs `97.2%` status quo; `notes/11`). Anchor jitter alone creates
cross-block collisions and is not a clean fix.

## Proposal

### 1. Refresh the tree cache before building each transfer (primary)

In the transfer entry points, ensure the wallet's tree cache is synced to the
current chain tip before `create_transactions_2`:

- `wallet_rpc_server::on_transfer` (`wallet_rpc_server.cpp:1261`)
- `wallet_rpc_server::on_transfer_split` (`wallet_rpc_server.cpp:1330`)
- `simple_wallet::transfer_main` (`simplewallet.cpp:6383`)

The sync can be a lightweight tree-only refresh (or wait for the existing
auto-refresh thread to finish the current cycle), rather than a full wallet
refresh if that is cheaper. After the sync, `tree_cache.n_synced_blocks() - 1`
reflects the current tip; a single tx or a small batch then uses the public tip
anchor shared with other tip-tracking wallets, not a stale batch snapshot.

### 2. Batch builders: refresh between chunks

For `transfer_split` / exchange batch builders, do not build an arbitrarily
large set of transactions against one snapshot. Either:

- refresh/re-anchor between chunks of at most K transactions (K=100 capped the
  largest linked chunk at 100 in replay), or
- build and broadcast one transaction at a time against a fresh tip.

### 3. Offline/cold signing: fresh snapshot per tx

The offline signer cannot refresh the tree itself. The online side should
provide a fresh synced snapshot per transaction (or a small capped batch),
rather than handing one snapshot to a large batch. If the proof is generated
offline, the online side should rebuild/re-anchor the FCMP++ proof at broadcast
time when the snapshot is stale.

Note: changing `reference_block` after the membership proof is generated
invalidates the proof. Re-anchoring must happen **before proof generation**
(or the proof must be regenerated); it is not a transaction-field rewrite.

### 4. Do not rely on jitter alone

Independent anchor jitter fragments the largest batch but creates pervasive
cross-block shared-`R` collisions (`96–99.7%` of txs in cross-block `n>=10`
clusters; `notes/11`). If randomization is considered, it must be evaluated on
mixed mainnet traffic and should not replace fresh-tip anchoring.

## Tests / acceptance

- Wallet-rpc integration: mine a block, send two sequential transactions
  without manual refresh; verify they use the fresh tree tip (and, if built
  across a block boundary, do not reuse a stale anchor for a large batch).
- `transfer_split` batch test: verify chunk cap / refresh behavior and measure
  the number of distinct `reference_block` values and max shared-anchor cluster.
- Regression: no change to membership proof validity; no new RPC fields needed.
- Replay check: on the 762k-tx stressnet dataset, re-anchor policy gives 0%
  cross-block shared-`R` clusters vs 97.2% status quo.

## Caveats

- This is a design proposal, not an implemented patch; wallet2 code and
  refresh cost need maintainer review.
- Stressnet is single-actor and wallet2-only; mainnet mixed-traffic behavior
  must be re-measured after FCMP++ activation.
- The mitigation removes the shared-`R` batch signal; it does not make
  `reference_block` itself unlinkable to a public tip cohort (same-block txs
  still share the tip anchor by design).
