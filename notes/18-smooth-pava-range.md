# Smoothed-PAVA `f_S` range on stressnet and mainnet stand-in

**Date:** 2026-12-30
**Purpose:** use the more stable smoothed-PAVA estimator (instead of noisy
2-component Beta) to propagate the window-dependent `f_S` into the anonymity
bracket and report a range.

## Method

- Input: bootstrap point (`b=0`) PAVA curves from `notes/17` for five windows:
  recent100k (corrected decoy tip), w3750, w3550, w3350, w3150.
- Apply the same moving-average density smoother (window 21) used in the
  bootstrap analysis.
- Generate age priors by inverting the per-window decoy samples at each window's
  own `ref_tip`.
- Run `migration_rho.py` on:
  - beta stressnet (`N_t = 9,489,139`),
  - mainnet ring-era stand-in (`N_t = 171,276,181`, tip 3,839,525), fetched once
    and evaluated for all five priors.

## Stressnet bracket (smooth PAVA)

| window | A_inf realistic | rho realistic | A_inf oracle @0.1% | oracle gap @0.1% |
|---|---:|---:|---:|---:|
| recent100k (corrected) | 2,089.5 | 4,541 | 343.2 | 6.09x |
| w3750 | 428.4 | 22,151 | 54.0 | 7.93x |
| w3550 | 152.6 | 62,189 | 69.3 | 2.20x |
| w3350 | 45.8 | 207,184 | 41.0 | 1.12x |
| w3150 | 257.4 | 36,867 | 65.2 | 3.95x |

Range: **A_inf realistic 45.8–2,089.5** (factor ~46), `rho` 4,541–207,184,
oracle gap **1.12x–7.93x** at 0.1% adoption.

## Mainnet ring-era stand-in (smooth PAVA)

| window | A_inf realistic | rho realistic | A_inf oracle @0.1% | oracle gap @0.1% |
|---|---:|---:|---:|---:|
| recent100k (corrected) | 49,628 | 3,451 | 21,787 | 2.28x |
| w3750 | 9,802 | 17,473 | 5,668 | 1.73x |
| w3550 | 8,309 | 20,614 | 7,005 | 1.19x |
| w3350 | 4,525 | 37,854 | 3,793 | 1.19x |
| w3150 | 8,973 | 19,088 | 5,533 | 1.62x |

Range: **A_inf realistic 4,525–49,628** (factor ~11), `rho` 3,451–37,854,
oracle gap **1.19x–2.28x** at 0.1% adoption.

## Reading

- **Estimator choice matters:** the smooth-PAVA stressnet range
  (`45.8–2,089.5`) is much wider than the Beta2-prior range from `notes/17`
  (`55–326`); mainnet smooth range (`4,525–49,628`) differs from the Beta2
  extreme-window range (`3,162–11,458`).
- **No single validated floor:** the window-to-window spread dwarfs
  within-window bootstrap noise (`notes/17`), and both direct and BJR methods
  vary strongly by window. Report a window-dependent range, not `195` / `9,069`
  (those were also based on the mismatched recent decoy tip).
- **Absolute anonymity floor is still prior-driven and provisional.** The
  relative result remains: effective anonymity is far smaller than the nominal
  output set, and the upgrade-oracle gap is modest-to-moderate (1.1–7.9x) and
  depends on `f_S`/adoption.
- **Mainnet FCMP++ is not live:** the mainnet numbers are a ring-era output-age
  shape proxy, not a live FCMP++ prediction.

## Caveats

- Stressnet is beta, spam-like traffic with unverified actor attribution.
- Smooth-PAVA priors aggregate PAVA steps into ~300–560 age rows; this is a
  coarse nonparametric representation.
- Min-entropy metric only; Shannon/effective-ring will differ.
- The underlying `f_S` remains window-dependent; the OSPEAD aggregate artifact
  or a robust weekly/nonstandard-mixture estimator is still needed before
  claiming a validated `f_S`.

## Files

- `results/smooth_pava_range.json` — summary ranges
- `results/rho_stressnet_fS_smooth_*.csv`, `results/rho_mainnet_fS_smooth_*.csv` — bracket rows
- `results/fs_smooth_pava_*.csv` — smooth PAVA point curves
- `scripts/make_prior_smooth.py`, `scripts/mainnet_multi_smooth.py` — propagation tools
