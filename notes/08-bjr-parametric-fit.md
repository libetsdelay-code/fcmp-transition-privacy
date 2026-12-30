# BJR + Patra-Sen + parametric `f_S` calibration

**Date:** 2026-12-28
**Data:** mainnet ring-16 sample `rings_100k.csv` (100,002 rings, heights
3,821,674–3,822,910, 1,236-block window; 1,600,032 ring-member ages), plus
2,000,000 wallet2 `GammaPicker` decoy ages at tip 3,838,073.

> **Correction (2026-12-30):** all recent100k/BJR30/BJR100k/16-bootstrap/K-II
> numbers in this note used decoy samples at tip 3,838,073, **15,163 blocks
> after** the rings_100k heights. With the correct per-window decoy at
> `ref_tip=3,822,910`, recent100k direct Beta2 is **15.335%** (smooth PAVA
> 22.582%, PAVA raw 48.647%, tail>0.8 0.361). The earlier 23.573% match to
> OSPEAD 23.54% was an artifact of the mismatched decoy tip. Multi-window
> `w3750/w3550/w3350/w3150` results used per-window decoys and are unaffected.
> See `17-fs-bootstrap-uncertainty.md`.
**Target:** OSPEAD Milestone 2 published status-quo MAP-decoder baseline:
23.540% attack success / effective ring 4.20.

## What was run

1. **BJR two-pass decomposition** on 30,000 transformed rings (`K = 4`,
   `II = 10`, Chebyshev basis, 8 workers). Transformed ages are decoy-empirical
   CDF values in `[0,1]`, so decoys are uniform.
   - Mixing proportions: `0.9596 / 0.0361 / 0.0018 / 0.0002`; selected component
     is the 0.9596 one.
   - Patra-Sen (`alpha = 1/16`) on the selected component gives a spiky/plateau
     CDF; raw MAP success on that CDF is **58.9%**.
   - The BJR estimate clips the upper tail to `Fs = 1` at `s = 0.784`, leaving
     zero mass on old ages. A 2-component Beta fit to the BJR CDF gives 22.685%
     but inherits that light tail (mean age ~1.2 days), inconsistent with the
     direct estimator and OSPEAD's heavy real-spend tail.
2. **Direct Patra-Sen sanity check** in age space:
   `F_real = 16 F_obs - 15 F_decoy` on the decoy-quantile grid. This is noisy
   pointwise, so it was projected to a monotone CDF with PAVA. It confirms the
   heavy tail (roughly 13% of real spends above the decoy 95th-percentile age,
   ~117k blocks) and the young mass.
3. **Parametric fit** to the PAVA CDF: 2-component Beta mixture in transformed
   space, fitted by least squares on a 2,000-point grid:
   - `0.4251 * Beta(0.2959, 0.2619) + 0.5749 * Beta(14.870, 14.373)`
   - MAP success **23.573%**, effective ring **4.242** (OSPEAD target 23.540% /
     4.20; difference 0.03 pp / 0.04 effective ring).
   - Predicted observed ring-age mixture `(15/16 decoy + 1/16 f_S)` matches the
     observed ring-member quantiles: p10 45 vs 41, p25 183 vs 179, p50 1,043 vs
     1,051, p75 6,606 vs 6,563, p90 38,981 vs 42,702, p95 132,504 vs 135,554.
     The p99 tail is noisy (813,659 predicted vs 692,215 observed).

The mixture is U-shaped in `s`: one component supplies the young spike and old
tail, the other the central mass. It reproduces the OSPEAD attack-success
calibration while preserving the heavy tail that the 30k-ring BJR estimate
clipped.

## Updated stressnet bracket (`N_t = 9,489,139`)

`migration_rho.py` with `results/fS_age_blocks_direct.csv` (decoy-quantile
inversion of the fitted `f_S`) and the stressnet distribution:

| adoption a | A_inf realistic | rho realistic | A_inf oracle | rho oracle |
|---:|---:|---:|---:|---:|
| 0.001 | 195 | 48,729.1 | 79 | 120,161.6 |
| 0.010 | 195 | 48,729.1 | 86 | 110,461.5 |
| 0.100 | 195 | 48,729.1 | 124 | 76,578.8 |
| 0.200 | 195 | 48,729.1 | 162 | 58,462.5 |
| 0.500 | 195 | 48,729.1 | 182 | 52,132.1 |
| 1.000 | 195 | 48,729.1 | 195 | 48,729.1 |

Oracle/realistic ratio: **2.47x** at 0.1% adoption, **1.57x** at 1%, **1.20x**
at 20%, **1.07x** at 50%, 1.00x at 100%.

Against the gamma stand-in in `05-stressnet-migration-result.md` (A_inf 1,182,
rho 8,025.8), the calibrated prior makes the realistic floor ~6.1x stronger
(smaller guessing set) and reduces the low-adoption oracle gap from 4.09x to
2.47x. The absolute floor remains prior-driven and stressnet-specific.

## Caveats

- Single 2-day mainnet window; no anomaly-week exclusion and no nonstandard
  wallet filtering (the 100k sample predates the BJR 30k subset but the
  estimator does not exclude those rings).
- BJR with 30k rings is noisy; Patra-Sen amplifies CDF error 16x, which is why
  the raw BJR tail clips. The direct estimator avoids BJR decomposition but
  assumes the `GammaPicker` decoy model is exact; a slight decoy-tail mismatch
  is amplified 16x in the real-spend tail.
- The 2-component Beta fit is a parametric smoothing choice; it matches the
  OSPEAD MAP baseline and observed ring-age quantiles, not an independently
  validated `f_S` artifact. OSPEAD issue #2 for the aggregate artifact remains
  open.
- Stressnet has spam-like traffic with unverified actor attribution; not a mainnet prediction.

## 100k BJR + bootstrap uncertainty (2026-12-29)

Re-ran two-pass BJR on all **100,002** transformed rings (`K=4`, `II=10`, 8
workers), then ran 16 100k-row bootstrap replicates (7h queue, all completed):

- BJR100k mixing: `0.96043 / 0.03517 / 0.00168 / 0.00012` (selected 0.96043).
- BJR100k raw Patra-Sen MAP: **57.591%**; Beta2 fit: **22.527% / effective
  ring 4.44** (BJR30 Beta2: 22.685%).
- 16 bootstrap replicates, Beta2 fit:
  - attack success **22.93% ± 0.65** (median 22.94, range 21.91–24.06);
  - effective ring **4.36 ± 0.12** (range 4.16–4.56);
  - raw Patra-Sen attack 58.08% ± 1.55.
- Bootstrap mixing2: component 1 `0.9586 ± 0.0052`, component 3 `0.0361 ±
  0.0018`.

**The tail clipping is a BJR-model/procedure bias, not 30k-ring sampling
noise:** BJR100k Beta2 still has only `0.014%` mass at `s>0.8` (and ~0 at
`s>0.9`), vs `16.7%` for the direct Patra-Sen + Beta2 fit. The BJR bootstrap
distribution (22.93% ± 0.65) does contain OSPEAD's 23.54% (~0.9 sd above mean),
so it is consistent with the gate but biased low; the direct fit (23.573%) is
the better calibration. BJR's tail remains sensitive to its component
assumption / regularization even with 100k rings.

## K/II sensitivity (2026-12-30)

Ran 10 two-pass BJR variants on the 100k rings (7h queue; 10/14 variants
completed before the time budget):

| variant | dominant mixing | Beta2 MAP | eff ring | Beta2 tail `s>0.8` |
|---|---:|---:|---:|---:|
| K2, II10 | 0.9421 | 30.166% | 3.315 | 56.82% |
| K3, II10 | 0.9985 | 15.790% | 6.333 | 9.27% |
| K4, II5 | 0.9259 | 23.570% | 4.243 | 0.32% |
| K4, II8 | 0.9553 | 22.998% | 4.348 | 0.008% |
| **K4, II10** (standard) | **0.9604** | **22.527%** | **4.44** | **0.014%** |
| K4, II12 | 0.9603 | 22.477% | 4.449 | 0.016% |
| K4, II15 | 0.9565 | 21.009% | 4.760 | 0.022% |
| K4, II20 | 0.9431 | 24.110% | 4.148 | 0.018% |
| K5, II10 | 0.9427 | 22.638% | 4.417 | 0.035% |
| K6, II10 | 0.9456 | 21.800% | 4.587 | 0.034% |
| K8, II10 | 0.9238 | 15.561% | 6.426 | 0.386% |

Read:

- **The BJR estimate is model-sensitive:** Beta2 MAP spans 15.6–30.2% across
  variants; K=4 II variants span 21.0–24.1%. High-K/II runs produce negative
  mixing proportions (e.g., K6 component 6, K8 components), so the component
  fit is unstable; K=2/3/8 distort the tail.
- **K4, II5 matches the OSPEAD gate (23.570% / 4.243) but still clips the
  tail** (0.32% mass `s>0.8` vs 16.7% direct) and gives an unstable mixing
  vector (`0.926 / 0.075 / 0.004 / -0.002`). Matching the MAP gate alone does
  not validate the tail.
- The tail clipping is therefore robust to K/II within the stable K=4 region;
  the direct Patra-Sen + Beta2 fit (23.573%, 16.7% tail `s>0.8`) remains the
  preferred calibration for the recent 100k window.

**Important multi-window caveat (2026-12-30):** 30k-window tests gave Beta2
MAP 10.8–40.3% and `tail>0.8` 0.85–36.9%; the 100k follow-up gives direct
Beta2 MAP 17.0–40.4% and tail 2.3–38.8% (BJR Beta2 21.0–56.7%, with unstable
mixing). The single-window 23.57% match to OSPEAD is therefore not yet
time-validated; see `14-multiwindow-validation.md`.

## Files

- `results/variant_eval.csv` — K/II variant attack/eff-ring/tail results
- `results/patra_sen_second30.csv`, `results/mixing30.csv` — BJR30 output
- `results/patra_sen_second100.csv`, `results/mixing100.csv`,
  `results/fs_smooth_curves100.csv`, `results/bjr100_eval.txt` — BJR100k output
- `results/boot_eval.csv`, `results/bjr_bootstrap_summary.json` — 16 bootstrap replicates
- `results/direct_pava.csv` — direct Patra-Sen PAVA CDF on `s` grid
- `results/fs_direct_smooth.csv` — PAVA raw + Beta2 smoothed CDF
- `results/fS_age_blocks_direct.csv` — age-block PMF used by `migration_rho.py`
- `results/rho_stressnet_fS_direct.csv` — stressnet bracket rows
- `scripts/run_bjr_fcmp30.R`, `scripts/fit_direct.R`,
  `scripts/direct_patra.py`, `scripts/make_fs_direct.py` — wrappers (OSPEAD
  `bjr.R` / `patra-sen.R` required for the BJR run)
