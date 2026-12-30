# Correction: actor attribution, mempool dwell, and mitigation caveats

**Date:** 2026-12-30
**Status:** correction to framing in `notes/01`, `09`, `10`, `11`, `12`, `13` and the `#512` comments.

## What was overclaimed

1. **“Single-actor stressnet” / “my spammer.”** The stressnet being one
   actor's traffic is an assumption, not a confirmed fact. Shared
   `reference_block` clusters can contain many independent people/spam tools
   that built transactions against the same public tip or the same stale
   cache. Homogeneous shape/fee/extra fields make a common template/tool
   likely in the largest clusters, but do not prove a single actor.
2. **“Broadcast spread.”** What was actually measured is
   `G = T - reference_block`, `minG = min(T) - R`, and
   `span = max(T) - min(T)`. A `minG=1` cluster means the first mined tx
   anchored at `tip-1`; later txs sharing `R` may simply have been built at
   that tip and waited in a full mempool, slow blocks, or fee queue. The long
   `G` tail is **mempool/mining spread**, not proof of a batch builder
   broadcasting over many blocks.
3. **Mitigation replay.** The `reanchor_broadcast` replay used `R'=T-1` per tx,
   which assumes the tx is built/re-anchored immediately before its mining
   block (zero mempool dwell). Under congestion, a tx anchored at broadcast
   can still wait many blocks and independent txs broadcast in the same block
   still share the public tip. The 0% vs 97.2% cross-block result is an
   **idealized upper bound for stale-snapshot reuse**, not a realistic
   validation of per-tx refresh under mempool pressure.
4. **Per-tx refresh/rebuild is not a default recommendation.** Forcing a tree
   refresh and proof rebuild before every transaction is expensive, adds
   latency, complicates offline/cold signing, and may itself create a
   behavioral signal. The evidence does not support forcing it for ordinary
   hot wallets; default 20 s / 90 s refresh is fine for low-rate sequential
   sends.

## Revised mitigation stance

- Do **not** recommend per-tx refresh/rebuild as a universal fix.
- Target **batch / exchange / offline** workflows only:
  - cap reuse at K transactions (replay: K=100 caps the largest linked chunk at
    100);
  - refresh at batch/session boundaries rather than per tx;
  - for offline/cold signing, provide a fresh snapshot per signing session or
    small capped batch.
- Treat jitter as unproven: independent jitter fragments the largest cluster
  but creates pervasive cross-block collisions.
- Any mitigation must be evaluated with a mempool-aware model (build-time
  anchor + queue delay), not `R'=T-1`.

## What the data still supports

- `reference_block` is exact build-time metadata: two txs with identical `R`
  built against the same tree snapshot (or at least the same cached tip).
- Shared-`R` grouping recovers coherent, internally uniform clusters; when `R`
  is non-public/old **and** the cluster has homogeneous shape/fee/extra, that
  is evidence of a common build workflow, though not proof of one actor.
- Public-tip sharing (`R=T-1`) is expected and benign; it does not identify an
  actor.
- `G` tails can arise from slow blocks, full mempool, and fee ordering as well
  as stale build snapshots.

## What would resolve the remaining ambiguity

- Stressnet mempool arrival times / txpool history (not just mined height).
- Fee vs `G`/span and block-fullness correlation.
- Compare homogeneous-template clusters with mixed-shape/fee clusters.
- Mempool-aware mitigation replay instead of `R'=T-1`.

See also `notes/14-multiwindow-validation.md` for the separate `f_S`
time-stability caveat, `notes/16-mempool-fee-test.md` for the
fee/slow-block/full-block test, and `notes/17-fs-bootstrap-uncertainty.md` for
the bootstrap/decoy-tip correction.
