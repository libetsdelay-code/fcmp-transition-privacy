# FCMP++ anonymity analysis v2: `reference_block` — no age leak, but a batch-linkability side-channel

**Date:** 2026-12-14 · **Node:** `seraphis-migration/monero` `v0.19.0.0-beta.3.1` (verified), `--testnet`
FCMP++/Carrot beta stressnet, synced. Supersedes v1 (which left the `G` distribution unquantified).

> **Correction (2026-12-30):** actor attribution is not confirmed. Shared `R`
> can include independent txs built at the same public tip or waiting through
> slow blocks, a full mempool, or fee ordering. “Batch” below means a
> shared-anchor homogeneous cluster, not proof of one actor. The mitigation
> direction is not a validated per-tx fix. See `15-actor-mempool-caveat.md`.

## Summary

- **(v1, holds) No spent-output-age leak.** The wallet anchors `reference_block = n_tree_synced_blocks − 1`
  (`tx_builder.cpp:1136`), independent of the spent output. The decoy/spend-age attack has no FCMP++ analogue.
- **(v2, new) `G = T − reference_block` is NOT uniform** — median 1 but a long tail to 86, and it clusters.
- **(v2, the real finding) Shared-`reference_block` linkability.** Transactions built against one tree
  snapshot carry the *same* R. When that R is unusual (old/stale), it links the txs as one actor's batch —
  a behavioral side-channel the membership proof itself does not create.

## G distribution (measured, ~1,900 txs across the post-fork chain)

| G | share | population |
|---|-------|-----------|
| 1 | ~59% | hot wallets tracking the tip (R = tip−1) |
| 2 | ~21% | tip − 1 build + 1 block mempool dwell |
| 3–13 (scattered) | ~2–3% | longer mempool dwell |
| **15–17, 25, 66, 86** (spikes) | ~18% | **batch-signed clusters (below)** |

min 1, max 86, median 1, mean ~2.3. `n_tree_layers` constant at 5 over the whole range.

So `G` decomposes as **`G = sync_lag + mempool_dwell + 1`** (deterministic from the code). For a
tip-tracking hot wallet both lags are ~0 → G≈1–2. Larger G means the signer anchored to an older tree
root (stale/offline/batched) or the tx waited a long time to be mined.

## The batch-linkability finding

Zooming into blocks 3,103,700–3,106,100, the large-G population is **16-output txs emitted in batches**,
each batch sharing **one** `reference_block`:

| shared R | # txs in batch | mined in blocks | G | shape |
|----------|---------------|-----------------|---|-------|
| 3,105,584 | 96 | 3,105,600 (+few @3,105,650) | 15–17 | 2-in/16-out |
| 3,105,435 | 55 | 3,105,450 | 15 | 2-in/16-out |
| 3,104,841 | 49 | 3,104,850 | 9 | 2-in/16-out |
| 3,105,075 | 45 | 3,105,100 | 25 | 8-in/16-out |
| 3,106,033 | 45 | 3,106,050 | 17 | 2-in/16-out |
| 3,103,933 | 37 | 3,103,950 | 16–17 | 2-in/16-out |

**Mechanism:** a tool builds many txs against a single snapshot tree root R, then broadcasts them; they
get mined over the next ~15–17 blocks, so they share R exactly and show a growing G. **Grouping by
`reference_block` recovers the entire batch as one actor's output** — dozens of transactions linked,
with identical shape (2-in/16-out) as a corroborating feature.

### The claim, corrected after digging into an actual cluster

⚠️ An earlier draft of this section claimed linkability was "proportional to how rare the shared R is" —
that a stale/old anchor would *stand out* against normal tip-tracking traffic. **Digging into a real
cluster did not support that**, and the claim is withdrawn. What the dig does and doesn't show:

**What holds (demonstrated).** Grouping by exact `reference_block` recovers a *coherent, internally
uniform batch*. The R=3,103,723 cluster: 1,193 sampled txs, every one 1-in/2-out, `n_tree_layers=5`,
identical `tx_extra` length (44 B), `unlock_time=0`, spread across 18 blocks. That is unmistakably one
coordinated batch, and shared R is what groups it. The **mechanism** — txs built against one tree
snapshot carry the same anchor and are groupable by it — is real.

**What does NOT hold (withdrawn).** The "it stands out because its anchor is rare" framing. In the blocks
that batch spans, *every* block is full of other txs anchored to *other* older blocks too (3103721,
3103718, 3103716, 3103713, 3103706 …) — the region is a **soup of many overlapping stale-anchored
batches**, not one stale batch against a clean tip-tracking backdrop. So on this data a batch does **not**
visibly stand out against independent normal traffic, and the earlier "98.6% single-block / ~10%
cross-block rarity" interpretation is misleading: cross-block anchor reuse is *common* here, not a rare
standout. The stressnet may be spam-like traffic running many parallel jobs
(or multiple actors); the data cannot distinguish one actor's jobs from a crowd.

**Honest net:** FCMP++ removes the per-tx spend-age leak (solid), and shared `reference_block` is a real
*build-time* grouping mechanism (demonstrated). Whether it distinguishes *independent real actors* cannot
be shown on the stressnet (actor attribution unverified) — that needs mixed mainnet traffic. It links *builds*, not *spends*,
and never touches the membership proof's unlinkability.

## Mainnet relevance (generalization — stated carefully)

The traffic observed here is spam-like stressnet traffic; attribution to one actor is unverified, so this is *not* evidence about
real user behavior. But the mechanism is protocol-level and will apply on mainnet to any workflow that
signs a batch against one tree snapshot:
- **Exchange batch withdrawals** (many outputs, built together) → shared R links the batch.
- **Offline / cold / hardware signing** → the offline signer anchors to whatever snapshot the online side
  handed it; if several txs are signed from one snapshot, they share R. (Hardware wallet isn't functional
  on the stressnet yet, so this is reasoning, not measurement.)
- **Consolidation / churn tools** that pre-build.

A hot wallet tracking the tip is unaffected (its R = current tip, shared with everyone).

**Mitigation direction (for discussion with MRL, not a claim):** have wallets re-anchor each tx to the
current tip at broadcast time, or jitter/standardize `reference_block` selection so a batch doesn't expose
a shared rare R.

## Honest caveats

- Stressnet, beta; traffic is spam-like and actor attribution is unverified, not a measured real-wallet population. The *mechanism* is what
  generalizes, not these numbers.
- Not yet measured: cross-wallet G across genuinely independent *implementations* (the stressnet is
  effectively wallet2 + spam-like traffic; actor attribution unverified). Needs more wallet diversity or mainnet data.
- "Rarity of R" as a linkability metric is argued, not yet quantified against a realistic mixed-traffic
  baseline (on mainnet you'd estimate how many independent parties share a given R per block).

## Conclusion

FCMP++ closes the decoy/spend-age leak **and** the anchor selection is spent-output-independent — both
strong positives. The residual surface is not age but **build-time behavior**: `reference_block` is a
batch-linkability side-channel whose strength scales with how unusual the shared anchor is. Hot,
tip-tracking wallets are fine; batch/offline/cold signers expose a shared rare R that groups their
transactions. This is the concrete, quantified successor to decoy-selection fingerprinting in the
FCMP++ era — and a clean, implementation-level thing to raise with MRL.

---
*Data: `g_dist.csv` on the node (T,R,G,layers,nin,nout). Reproduce: decode chain txs, group by
`rctsig_prunable.reference_block`, cross-tabulate G × n_out; inspect batches sharing one R.*

## Update (2026-12-28): 35,267-tx window

A complete 1,501-block window (`3,105,500–3,107,000`) with 35,267 FCMP++ txs
refines the picture in `09-large-g-measurement.md`:

- G: 64.84% = 1, 15.37% = 2, 5.84% = 3–13, 13.95% > 13 (median 1, max 92).
- Shared-`R` decomposition: only **0.17%** of txs have an anchor already >2
  blocks stale at their first mined block (`minG > 2`); **19.4%** have G > 2
  because they belong to a `minG=1` batch reused over multiple blocks.
- The largest shared-`R` batch (`R=3,105,584`) links **4,096 txs over 90
  blocks** (all 2-in/16-out), not the 96 seen in the 893-tx sample; top three
  long-span clusters cover 18.1% of the window.
- Same-block tip bursts (`R=T-1`) are public-tip clusters, not stale batches;
  799/1,178 blocks contain ≥2 distinct anchors, so shared `R` groups builds but
  does not stand out as rare on this stressnet (actor attribution unverified).
