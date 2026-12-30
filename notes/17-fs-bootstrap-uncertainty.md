# `f_S` bootstrap uncertainty and decoy-tip correction

**Date:** 2026-12-30
**Purpose:** distinguish real between-window variation from within-window
sampling/estimator noise, and check the decoy reference tip used for each
window.

## Critical correction: recent100k decoy tip was mismatched

The earlier recent100k baseline (`23.573% / 4.242` direct Beta2, `22.527%`
BJR100k, `22.93% ± 0.65` bootstrap) used decoy samples generated at
`ref_tip = 3,838,073` (current node tip at the time), while `rings_100k.csv`
was collected at heights `3,821,674–3,822,910` — **15,163 blocks earlier**.

Decoy age quantiles differ between those tips (p50 1031 vs 975 blocks; p25
172 vs 145), and Patra-Sen amplifies the CDF difference by 16x. Recomputing
with the correct per-window decoy at `ref_tip = 3,822,910`:

- recent100k direct PAVA raw: **48.647%**
- recent100k smoothed PAVA: **22.582%**
- recent100k Beta2: **15.335% / eff 6.521**, `tail>0.8 = 0.361`

So the earlier **23.573% match to OSPEAD 23.54% was an artifact of the
mismatched decoy tip**; BJR100k/30k, the 16 BJR bootstraps, and the BJR K/II
sensitivity runs also used that mismatched recent-window decoy and are not
valid for the recent window. The multi-window `w3750/w3550/w3350/w3150`
100k results used per-window decoys at each window's own `ref_tip` and are
not affected by this bug.

## Bootstrap method

For each of 5 windows (recent100k corrected, w3750, w3550, w3350, w3150):
- 100 bootstrap resamples of ring inputs (100k rows each), grid 1,000 points;
- decoy samples generated from the cumulative offset slice through that
  window's `ref_tip`;
- three estimators:
  1. raw PAVA on `16 F_obs - 15 F_decoy`;
  2. smoothed PAVA (moving-average density, window 21);
  3. 2-component Beta fit on the PAVA CDF.

## Results

| window | PAVA raw point (boot sd) | smooth point (boot sd) | Beta2 point (boot sd) | Beta2 90% CI | Beta2 tail>0.8 (boot sd) |
|---|---:|---:|---:|---:|---:|
| recent100k (corrected) | 48.65 (0.38) | 22.58 (0.20) | **15.33** (0.25) | 14.99–15.78 | 0.361 (0.006) |
| w3750 | 63.29 (0.34) | 42.08 (0.30) | **40.43** (0.31) | 39.93–40.88 | 0.388 (0.006) |
| w3550 | 64.98 (0.30) | 37.49 (0.30) | **17.15** (6.43) | 16.24–32.03 | 0.073 (0.021) |
| w3350 | 68.12 (0.34) | 43.02 (0.22) | **27.98** (2.82) | 21.63–29.14 | 0.023 (0.011) |
| w3150 | 57.12 (0.37) | 28.54 (0.19) | **18.27** (2.60) | 9.59–18.61 | 0.279 (0.005) |

Variance decomposition across the 5 windows:

| estimator | between-window SD | mean within-bootstrap SD | ratio |
|---|---:|---:|---:|
| PAVA raw attack | 7.71 | 0.35 | **22.3x** |
| smoothed PAVA attack | 8.89 | 0.24 | **37.0x** |
| Beta2 attack | 10.49 | 2.48 | **4.2x** |
| smoothed PAVA tail>0.8 | 0.163 | 0.006 | **29.2x** |
| Beta2 tail>0.8 | 0.167 | 0.010 | **17.0x** |

## Reading

- **Between-window variation dominates bootstrap sampling noise** for every
  estimator: PAVA/smooth ratios 22–37x; Beta2 ratio 4.2x because Beta2 fitting
  itself is noisier on some windows (w3550 bootstrap SD 6.4; w3350/w3150 2.6–2.8).
- **The window variation is real (or driven by per-window decoy/nonstandard
  components), not 100k sampling noise.** Smooth PAVA is the most stable
  within-window estimator (SD 0.2–0.3% attack, 0.5–0.7% tail).
- **No single-window `f_S` is time-valid.** The recent100k corrected Beta2
  `15.33%` no longer matches OSPEAD 23.54%; the old `23.57%` match was a
  decoy-tip bug.
- **Stressnet bracket range across the four correct 100k windows:**
  - `A_inf_realistic`: **55.0–326.2** (factor ~6)
  - `rho_realistic`: **29,094–172,375**
  - oracle gap at 0.1% adoption: **1.35x–9.30x**
  - The earlier `A_inf=195` / `9,069` numbers were based on the mismatched
    recent decoy and must be treated as invalid/provisional; report a range
    across windows, not a single floor.
- Smoothed-PAVA propagation to both networks is in
  `18-smooth-pava-range.md`: stressnet `A_inf` 45.8–2,089.5, mainnet stand-in
  4,525–49,628 across the five windows; absolute floors remain provisional.

## OSPEAD artifact search (2026-12-30)

- Checked the `Rucknium/OSPEAD` repository tree, releases, docs, and
  supplementary links: no aggregate `nonparametric-real-spend.qs` / Monero
  real-spend artifact is committed; releases contain only PDFs/plan assets.
- The supplementary-data URL from the README is not reachable; issue #2
  remains open.
- Therefore no external anchor is currently available; the window-dependent
  smoothed-PAVA range in `18-smooth-pava-range.md` is the best defensible
  statement, and no single absolute anonymity floor should be published.

## Files

- `results/bootstrap_uncertainty.json` — bootstrap stats + variance decomposition + stressnet range
- `results/boot_summary_*.csv`, `results/beta2_summary_*.csv` — per-window bootstrap summaries
- `results/rho_stressnet_fS_w*.csv` — stressnet bracket per window prior
- `scripts/bootstrap_windows.py`, `scripts/fit_boot_beta.R`,
  `scripts/make_prior_window.py` — bootstrap/estimator/prior tools
- `results/fs_direct_100k_w*.csv`, `results/fs_bjr_100k_w*.csv` — window curves
