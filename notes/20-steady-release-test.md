# Steady-release test: queueing or snapshot reuse?

**Date:** 2026-12-31

## Idea

If transactions wait in a full mempool, the number mined per block follows
block capacity. If they are released at a steady rate and mined at once, the
number per block follows the time since the previous block.

## Result

`R=3,105,584` (4,096 txs, 2-in/16-out, 92 blocks, 90 with cluster txs):

- txs per block vs block interval: **r = 0.99** (shuffled intervals: -0.07);
- about 17.5 txs/min for 234 minutes;
- no other txs in the span.

So these txs were not queueing. They were released steadily while all using
the same old anchor. This supports snapshot reuse for this cluster.

Across the 319 clusters with span >= 10 and n >= 10:

| class | clusters | txs |
|---|---:|---:|
| steady release (r > 0.9) | 11 | 11,174 |
| mostly in saturated blocks | 124 | 196,484 |
| neither | 184 | 125,494 |

Only 1 cluster passes with shuffled intervals. All 11 are 2-in/16-out and
seven have exactly 512 txs, which suggests a common tool, not a proven actor.

## Limits

- The two largest clusters (`R=3,103,723` and `R=3,103,828`) are in the
  saturated group. For them the mempool explanation raised on #512 stands.
- 11 of 319 long clusters is a small minority. This is stressnet behaviour and
  says nothing about how common the pattern would be on mainnet.
- No mempool arrival times were available; release times are inferred.

## Files

- `scripts/cluster_arrival_test.py`
- `results/g_dist_full.csv.gz`, `results/blocks_full.csv`
