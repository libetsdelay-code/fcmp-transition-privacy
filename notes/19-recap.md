# FCMP++ transition privacy - project recap

**Date:** 2026-12-31
**Repository:** https://github.com/libetsdelay-code/fcmp-transition-privacy

## 1. What this project is about

FCMP++ replaces Monero's 16-member ring with a proof over the whole output
set. We studied:

1. Does FCMP++ leak spend age? (No.)
2. Does it introduce new metadata? (`reference_block` snapshot anchor.)
3. How small is effective anonymity during the transition?
4. What can wallets do about shared `reference_block` anchors?

## 2. What we did

### A. Effective anonymity bracket
- Built `migration_rho.py` to compare nominal set size with effective
  anonymity under a spend-age prior `f_S` and an upgrade-oracle model.
- Stressnet: `N_t = 9,489,139` outputs.
- Mainnet ring-era stand-in: `N_t = 171,276,181` outputs.
- Compared gamma prior, uniform, provisional f_S, and window-dependent f_S.

### B. f_S calibration
- Collected ring-16 mainnet samples and built direct Patra-Sen + PAVA,
  BJR + Patra-Sen, Beta2 fits, and bootstrap uncertainty.
- Discovered and corrected a decoy-tip bug: earlier recent100k calibration
  used decoy samples at tip 3,838,073 while rings were from 3,821,674-3,822,910.
- Corrected recent100k direct Beta2 is 15.335% (smooth PAVA 22.582%),
  not the earlier 23.573% OSPEAD match.
- Tested 100k-ring windows: direct Beta2 17.0-40.4%; BJR 21.0-56.7%;
  BJR mixing unstable (negative components; w3150 selects component 4).
- Bootstrap 100 resamples/window: between-window variation dominates
  within-window bootstrap noise (PAVA raw 22x, smooth PAVA 37x, Beta2 4.2x).
- Smooth PAVA propagated ranges:
  - stressnet A_inf realistic: 45.8-2,089.5
  - mainnet stand-in: 4,525-49,628
  - oracle gaps at 0.1%: 1.12-7.93x / 1.19-2.28x
- OSPEAD aggregate artifact was not found in repo/releases; issue #2 open.

### C. reference_block / G measurement
- Full post-fork stressnet collection: 762,381 FCMP txs across 8,590 blocks.
- G = T - reference_block: median 2, mean 4.88, max 2,010.
- Largest shared anchor R=3,103,723 links 11,004 txs over 27 blocks
  (1-in/2-out).
- Largest 2-in/16-out cluster R=3,105,584 links 4,096 txs over 90 blocks.
- 4.26% of txs start >2 blocks stale; 22.2% have G>2 from mempool/mining
  spread; 36.4% are in long-span minG=1 clusters.
- Shared R groups builds; actor attribution is NOT confirmed.

### D. Mempool / fee / slow-block test
- Added block headers (53,788 blocks) and fee/slow-block analysis.
- High-G txs have HIGHER fee percentile/IO, not lower.
- Cluster span is uncorrelated with slow/full blocks (correlations near 0).
- Early 1-in/2-out clusters sit in extremely full equal-fee blocks;
  capacity/equal-fee spillover is possible.
- The 2-in/16-out R=3,105,584 cluster is not explained by congestion:
  blocks mostly not full, high fee percentile, same shape/extra -> snapshot
  reuse remains the stronger explanation, though not proof of one actor.

### E. Wallet refresh behavior and mitigation
- Code: wallet-rpc refresh 20 s; wallet-cli 90 s; tx_builder.cpp:1136 anchors
  to cached tree tip; transfer paths do not force a sync.
- Live wallet2 test: sequential and transfer_split txs built between refreshes
  shared reference_block; after block+refresh the anchor advanced.
- Idealized replay R'=T-1: cross-block clusters 0% vs 97.2% status quo.
- Jitter fragments the largest cluster but creates pervasive cross-block
  collisions (96-99.7% of txs).
- Cap reuse K=100 caps the largest linked chunk at 100.
- Revised mitigation: NOT per-tx refresh by default; target batch/exchange/
  offline workflows with capped reuse and session-level fresh snapshots.

## 3. Main findings

1. FCMP++ removes the old spend-age/decoy leak.
2. reference_block is exact build-time metadata and can group shared-snapshot
   clusters (up to 11,004 txs in the full stressnet collection).
3. Actor attribution is unverified: many independent txs could share a public
   tip or wait through slow blocks/full mempool/fee ordering.
4. Simple low-fee/slow-block congestion does not explain the G tail globally;
   the 2-in/16-out cluster is not explained by congestion.
5. Per-tx tree refresh is not a proven default fix; batch/offline capped reuse
   is the more reasonable mitigation direction.
6. Effective anonymity is much smaller than nominal, but the absolute floor is
   prior-driven and window-dependent; no single validated floor.

## 4. Corrections made

- Actor attribution / mempool caveat: notes/15-actor-mempool-caveat.md.
- Decoy-tip bug: notes/17-fs-bootstrap-uncertainty.md.
- f_S multi-window variation: notes/14-multiwindow-validation.md.
- Public corrections posted to #512, #52, and OSPEAD #2.

## 5. Current published state

- Repo: https://github.com/libetsdelay-code/fcmp-transition-privacy
- M1 report: notes/10-m1-report.md (corrected caveat inside)
- M2 report: notes/12-m2-report.md
- Wallet2 proposal: notes/13-wallet2-mitigation-proposal.md
- Mempool/fee test: notes/16-mempool-fee-test.md
- Bootstrap/decoy-tip correction: notes/17-fs-bootstrap-uncertainty.md
- Smooth-PAVA ranges: notes/18-smooth-pava-range.md
- Latest commits: 6a7e88e, 2f25405, plus prior commits listed in git log.
- Public comments: #512 (wallet2 proposal + corrections), #52 (M2 closeout),
  OSPEAD #2 (artifact status + correction).

## 6. Next step and value

Next step: take the revised wallet2 batch/offline mitigation proposal to
wallet developers/MRL and, if accepted, prototype the smallest change
(refresh at batch/session boundary or cap snapshot reuse K).

Value:
- Completes M2 outreach/mitigation.
- Turns research into an actionable wallet change without forcing per-tx
  refresh.
- Independent of unresolved f_S; no more estimator sweeps needed.
- Keeps caveats intact: actor attribution unverified, mempool/fee effects
  possible, R'=T-1 replay idealized.

Only external dependency: OSPEAD aggregate artifact / reply on issue #2.
