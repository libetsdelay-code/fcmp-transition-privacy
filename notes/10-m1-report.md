# M1 report: calibrated `f_S`, stressnet bracket, and `reference_block`/`G`

**Date:** 2026-12-28
**Scope:** first public report for the FCMP++ transition-privacy work:
calibrated real-spend prior, effective-vs-nominal anonymity on the FCMP++
beta stressnet, and the large-sample `reference_block`/`G` measurement.

> **Correction (2026-12-30):** the `f_S` / `A_inf=195` / `9,069` numbers in
> this report used decoy samples at tip 3,838,073 for rings from
> 3,821,674–3,822,910. Correct per-window decoy at 3,822,910 gives recent100k
> direct Beta2 **15.335%** (smooth 22.582%); the earlier 23.573% OSPEAD match
> was a decoy-tip artifact. Across the four correct 100k windows the stressnet
> `A_inf_realistic` range is **55–326**. Treat all absolute floors in this
> report as provisional; see `17-fs-bootstrap-uncertainty.md`.

## Summary

- **Calibrated `f_S`.** Two-pass BJR on 30k ring-16 transformed ages, plus a
  direct Patra-Sen + PAVA path and 2-component Beta parametric fit, gives
  MAP-decoder attack success **23.573% / effective ring 4.242** against OSPEAD's
  published **23.540% / 4.20** baseline (`notes/08-bjr-parametric-fit.md`).
- **Stressnet anonymity bracket.** With the calibrated `f_S`, on the beta
  stressnet (`N_t = 9,489,139` outputs): realistic `A_inf = 195`
  (`rho = 48,729`); upgrade-oracle `A_inf = 79–195` (`rho = 120,162–48,729`);
  oracle/realistic gap **2.47x** at 0.1% adoption, **1.57x** at 1%, **1.20x**
  at 20%, collapsing to 1.00x at 100%.
- **Prior sensitivity.** The absolute floor and the oracle gap remain
  prior-dependent: realistic `A_inf` ranges from **35** (BJR light-tail fit) to
  **9,489,139** (uniform), with calibrated `f_S` at **195** and gamma at
  **1,182**. The calibrated prior is the preferred estimate; the range is the
  honest uncertainty.
- **Mainnet ring-era stand-in.** With the calibrated `f_S`:
  `N_t = 171,134,043`, realistic `A_inf = 9,069` (`rho = 18,871`), oracle gap
  **1.50x** at 0.1% adoption (vs `37,131 / 4,602` and `1.77x` under gamma).
- **`reference_block`/`G`.** Complete 1,501-block window with **35,267 FCMP++
  txs**: 64.8% `G=1`, 15.4% `G=2`, 14.0% `G>13`; only **0.17%** start >2 blocks
  stale, while **19.4%** have `G>2` from mempool/mining spread of a reused
  snapshot (actor attribution unverified). One shared anchor links **4,096
  txs over 90 blocks** (all 2-in/16-out).

## 1. Calibrated `f_S`

Details and caveats: `08-bjr-parametric-fit.md`.

- Input: 100,002 ring-16 rings (mainnet heights 3,821,674–3,822,910), 1.6M
  member ages; 2M `GammaPicker` decoy ages.
- BJR two-pass (`K=4`, 30k rings): mixing `0.9596 / 0.0361 / 0.0018 / 0.0002`;
  raw Patra-Sen MAP 58.9%, upper tail clipped at `s=0.784`.
- Direct Patra-Sen (`16 F_obs − 15 F_decoy`) + PAVA preserves the heavy tail;
  2-component Beta fit:
  `0.4251·Beta(0.2959, 0.2619) + 0.5749·Beta(14.870, 14.373)`.
- Calibration gate: **23.573% / effective ring 4.242** vs OSPEAD **23.540% /
  4.20**.
- Observed ring-age mixture validation matches p10–p95 (`p50 1,043 vs 1,051`,
  `p90 38,981 vs 42,702`); p99 tail noisy.

Caveat: single 2-day mainnet window; BJR with 30k rings is noisy and Patra-Sen
amplifies CDF error 16x; the direct path assumes the `GammaPicker` decoy model
is exact. The fit matches the OSPEAD MAP gate and observed ring-age quantiles,
not an independently published `f_S` artifact (OSPEAD issue #2 remains open).

## 2. Stressnet bracket (calibrated `f_S`)

`N_t = 9,489,139` outputs across 1,936,082 ages; `migration_rho.py` with
`results/fS_age_blocks_direct.csv`:

| adoption a | A_inf realistic | rho realistic | A_inf oracle | rho oracle | gap (real/oracle) |
|---:|---:|---:|---:|---:|---:|
| 0.001 | 194.7 | 48,729.1 | 79.0 | 120,161.6 | 2.47x |
| 0.010 | 194.7 | 48,729.1 | 85.9 | 110,461.5 | 2.27x |
| 0.100 | 194.7 | 48,729.1 | 123.9 | 76,578.8 | 1.57x |
| 0.200 | 194.7 | 48,729.1 | 162.3 | 58,462.5 | 1.20x |
| 0.500 | 194.7 | 48,729.1 | 182.3 | 52,132.1 | 1.07x |
| 1.000 | 194.7 | 48,729.1 | 194.7 | 48,729.1 | 1.00x |

### Prior sensitivity (stressnet)

| prior | A_inf realistic | rho realistic | A_inf oracle @0.1% | gap @0.1% |
|---|---:|---:|---:|---:|
| uniform | 9,489,139 | 1.0 | 951,281 | 10.0x |
| BJR light-tail Beta2 | 35.4 | 268,124.7 | 35.4 | 1.00x |
| calibrated direct Beta2 | 194.7 | 48,729.1 | 123.9 | 1.57x |
| gamma (wallet2 decoy) | 1,182.3 | 8,025.8 | 717.3 | 1.65x |

At 0.1% adoption the gap spans 1.00x–10.0x across these four priors; at 20%
it collapses to 1.00x–5.0x (uniform) and 1.00x–1.20x for the three
age-concentrated priors. The absolute floor spans ~5 orders of magnitude, so
the calibrated prior is load-bearing.

## 3. Mainnet ring-era stand-in

Mainnet output distribution at tip 3,838,114 (`N_t = 171,134,043`) for the
calibrated run; the gamma row is the earlier stand-in at `N_t = 170,860,907`
(`notes/03`). This is a shape proxy, not a live FCMP++ mainnet prediction.

| prior | A_inf realistic | rho realistic | gap @0.1% |
|---|---:|---:|---:|
| calibrated direct Beta2 (N_t=171,134,043) | 9,068.8 | 18,870.6 | 1.50x |
| gamma (N_t=170,860,907) | 37,131 | 4,602 | 1.77x |

Calibrated `f_S` oracle values: `A_inf = 6,059.0` at 0.1%, `7,737.4` at 1%,
`8,421.8` at 20%, `9,068.8` at 100%. The mainnet stand-in shows the same
qualitative result as stressnet: an absolute floor driven by `f_S`, a modest
low-adoption oracle gap, and collapse as adoption grows.

## 4. `reference_block` / `G` large-sample result

Details: `09-large-g-measurement.md`. Complete window 3,105,500–3,107,000
(1,501 blocks), 35,267 FCMP++ txs in 1,178 blocks; all `n_tree_layers=5`.

- G: min 1, max 92, mean 8.30, median 1; `G=1` 64.84%, `G=2` 15.37%,
  `G=3–13` 5.84%, `G>13` 13.95%.
- Shared-`R` clusters: 1,044 anchors; 903 have `minG=1`, 131 `minG=2`, 10
  `minG>2`. Only **0.17%** of txs start >2 blocks stale (`minG>2`); **19.4%**
  have `G>2` from a `minG=1` cluster's mempool/mining spread (not proof of
  batch broadcast).
- Top clusters: `R=3,105,584` links 4,096 txs over 90 blocks (all 2-in/16-out,
  extra_len 525); `R=3,106,033` links 2,062 over 77 blocks; `R=3,106,267`
  links 239 over 18 blocks. Top three long-span clusters cover 18.1% of the
  window.
- Same-block tip bursts (`R=T-1`) are public-tip anchors, not stale batches;
  799/1,178 blocks have ≥2 distinct anchors.

## 5. Caveats

- Single stressnet window with spam-like traffic; actor attribution is
  unverified; no independent-actor or mainnet-prevalence claim. Shared `R` can
  also arise from slow blocks/full mempool/fee ordering.
- `f_S` calibration uses a single 2-day mainnet window; tail uncertainty
  remains and drives the absolute floor.
- Min-entropy `A_inf` is one metric; Shannon / OSPEAD effective-ring will
  differ.
- The upgrade-oracle eligibility model ("youngest `a·N` outputs") is one model
  of post-upgrade receive behavior.

## Post-M1 validation (2026-12-29/30)

- BJR100k (`100,002` rings) + 16 bootstrap replicates: Beta2 MAP **22.93% ±
  0.65** (range 21.91–24.06), effective ring 4.36 ± 0.12. BJR100k point:
  22.527%; tail clipping persists (0.014% mass at `s>0.8` vs 16.7% direct), so
  the direct fit (23.573%) remains the preferred calibration.
- Full post-fork stressnet collection: **762,381 FCMP txs** / 8,590 blocks;
  largest shared anchor `R=3,103,723` links 11,004 txs over 27 blocks (early
  1-in/2-out spam); full mitigation replay confirms re-anchor at broadcast
  eliminates cross-block shared-`R` clusters (0% vs 97.2% status quo). See
  updated `08`, `09`, `11`.
- BJR K/II sensitivity (10 variants): Beta2 MAP spans 15.6–30.2%; K=4 II
  variants 21.0–24.1%. K4 II5 hits 23.57% but still clips the tail (0.32%
  `s>0.8`); high K/II gives negative mixing. Tail clipping is robust; direct
  fit remains preferred. Full table in `08` / `results/variant_eval.csv`.
- Multi-window direct validation: 30k windows gave Beta2 MAP 10.8–40.3% and
  `tail>0.8` 0.85–36.9%; the 100k follow-up gives direct Beta2 MAP 17.0–40.4%
  and tail 2.3–38.8% (BJR Beta2 21.0–56.7%, unstable mixing). Single-window
  calibration is not time-validated; absolute floors remain provisional. See
  `14-multiwindow-validation.md`.

## Files

- `notes/08-bjr-parametric-fit.md` — calibration details and caveats
- `notes/09-large-g-measurement.md` — large-sample G/cluster analysis
- `results/rho_stressnet_fS_direct.csv`, `results/rho_stressnet_fS_bjr.csv`,
  `results/rho_stressnet_gamma.csv`, `results/rho_stressnet_uniform.csv`
- `results/rho_mainnet_fS_direct.csv`
- `results/fS_age_blocks_direct.csv`, `results/fs_direct_smooth.csv`
- `results/g_dist_large.csv.gz`, `results/g_clusters_large.csv`,
  `results/g_large_summary.json`
