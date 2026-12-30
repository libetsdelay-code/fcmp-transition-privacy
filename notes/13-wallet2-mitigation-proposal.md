# Wallet2 mitigation options: batch/offline anchor reuse

**Date:** 2026-12-30
**Target:** `seraphis-migration/monero` `v0.19.0.0-beta.3.1` (wallet2)
**Related:** `notes/02-wallet-refresh-behavior.md`, `notes/06-stressnet-wallet-live-experiment.md`, `notes/11-anchor-policy-mitigation.md`, `notes/12-m2-report.md`, `notes/15-actor-mempool-caveat.md`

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

On the stressnet, shared anchors link large clusters (up to 11,004 txs over 27
blocks in the full collection; the largest 2-in/16-out cluster is 4,096 txs
over 90 blocks; `notes/09`). **Actor attribution is unverified:** shared `R`
can also arise from independent txs built at the same public tip and waiting
through slow blocks, a full mempool, or fee ordering. The `R'=T-1` replay in
`notes/11` assumes zero mempool dwell and is an idealized upper bound, not a
validated fix under congestion.

## Candidate mitigations for batch/offline workflows

**Per-tx tree refresh/proof rebuild is not a recommended universal fix.**
Ordinary hot wallets already refresh at 20 s/90 s; forcing a refresh before
every tx is expensive, adds latency, complicates offline/cold signing, and has
not been shown to help ordinary low-rate users.

### 1. Batch/exchange builders: cap snapshot reuse

For `transfer_split` / exchange batch builders, avoid building an arbitrarily
large set of transactions against one snapshot:

- cap reuse at K transactions and refresh at batch/session boundaries;
- do not reuse one snapshot across many blocks;
- K=100 caps the largest linked chunk at 100 in the idealized replay.

### 2. Offline/cold signing: fresh snapshot per session/small batch

The offline signer cannot refresh the tree itself. The online side should
provide a fresh synced snapshot per signing session (or a small capped batch),
not one snapshot for a large batch. If the proof is generated offline and the
snapshot is stale, the online side must regenerate/re-anchor the FCMP++ proof
before broadcast.

Note: changing `reference_block` after the membership proof is generated
invalidates the proof. Re-anchoring must happen **before proof generation**
(or the proof must be rebuilt); it is not a transaction-field rewrite.

### 3. Do not rely on jitter alone

Independent anchor jitter fragments the largest cluster but creates pervasive
cross-block shared-`R` collisions (`96–99.7%` of txs in cross-block `n>=10`
clusters; `notes/11`). Any randomized scheme must be evaluated on mixed
mainnet traffic and is not a proven replacement for capped reuse/fresh
sessions.

## Tests / acceptance

- Wallet-rpc integration: mine a block, send sequential transactions, and
  measure whether soft refresh at batch/session boundaries reduces stale
  anchor reuse without adding significant latency.
- `transfer_split` batch test: verify chunk cap / refresh behavior and measure
  distinct `reference_block` values and max shared-anchor cluster.
- Regression: no change to membership proof validity; no new RPC fields needed.
- Mempool-aware replay: model build-time anchor plus queue delay, rather than
  `R'=T-1`, before claiming a mitigation effect under congestion.

## Caveats

- This is a design options note, not an implemented patch; wallet2 code,
  refresh cost, and UX/maintainer review are required.
- Stressnet has spam-like traffic; **actor attribution is unverified** and
  wallet2-only; mainnet mixed-traffic behavior must be re-measured after
  FCMP++ activation.
- Shared `R` can arise from mempool/slow-block/fee effects; grouping by `R`
  does not prove a single actor.
- The mitigation removes shared-anchor reuse from stale snapshots; it does not
  make `reference_block` unlinkable to a public tip cohort (same-block txs
  still share the tip anchor by design).
