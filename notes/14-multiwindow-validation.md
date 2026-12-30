# Multi-window `f_S` validation (preliminary)

**Date:** 2026-12-30
**Goal:** test whether the single-window direct Patra-Sen + Beta2 calibration
(`23.573% / 4.242` on the 100k-ring recent window) is stable across mainnet
windows.
**Status:** negative / variance result — 30k windows showed large variation;
the 100k follow-up below confirms direct Beta2 MAP 17.0–40.4% and BJR 21.0–56.7%
across windows. The single-window calibration should not be treated as a
time-stable `f_S`.

> **Correction (2026-12-30):** the recent100k row below used decoy samples at
> `ref_tip=3,838,073` (15,163 blocks after the rings_100k heights
> 3,821,674–3,822,910). With the correct per-window decoy at `3,822,910`,
> recent100k direct Beta2 is **15.335%** (smooth PAVA 22.582%, PAVA raw
> 48.647%, tail>0.8 0.361). The `w3750/w3550/w3350/w3150` rows used
> per-window decoys and are unaffected. See
> `17-fs-bootstrap-uncertainty.md`.

## Method

- Fast ring extractor `scripts/ring_age_fast.py`: resolves output creation
  heights by bisecting the cumulative `rct_offsets_cache.bin` instead of
  per-output `get_outs` RPC. Verified against `ring_age_window.py`/`get_outs`
  on test rows (identical ages) and against `get_outs` for sample global
  indices.
- Four new mainnet windows, 30k ring inputs each (~480k ring-member ages):
  `w3750` (start 3,750,000), `w3550` (3,550,000), `w3350` (3,350,000),
  `w3150` (3,150,000); plus the existing 100k recent window
  (3,821,674–3,822,910).
- Per-window decoy samples: 1,000,000 `GammaPicker` draws using the cumulative
  offset slice through the window's `ref_tip`.
- Direct Patra-Sen: `F_real = 16 F_obs - 15 F_decoy` on a 2,000-point
  decoy-quantile grid, PAVA monotone projection, then 2-component Beta fit in
  transformed `s` space and MAP-decoder evaluation.

## Results

| window | rings | PAVA MAP | PAVA tail `>0.8` | Beta2 MAP | eff ring | Beta2 tail `>0.8` | Beta2 fit SSE |
|---|---:|---:|---:|---:|---:|---:|---:|
| recent100k (old decoy tip; invalid) | 100,002 | 66.96% | 17.3% | 23.573%* | 4.242 | 16.7% | 2.54 |
| recent100k (corrected decoy tip) | 100,002 | 48.65% | 35.3% | **15.335%** | 6.521 | 36.1% | 0.30 |
| w3750 | 30,119 | 69.23% | 36.9% | **40.338%** | 2.479 | 38.0% | 0.31 |
| w3550 | 30,069 | 67.08% | 11.9% | **10.835%** | 9.229 | 11.1% | 3.93 |
| w3350 | 30,027 | 80.26% | 0.85% | **26.901%** | 3.717 | 1.84% | 4.62 |
| w3150 | 30,134 | 68.45% | 16.6% | **18.501%** | 5.405 | 17.3% | 0.90 |

## Reading

- **Tail mass varies hugely across windows:** `tail >0.8` ranges from 0.85%
  (w3350) to 36.9% (w3750); the recent 100k window is 17.3%.
- **Beta2 MAP is not stable across 30k windows:** 10.8%–40.3% (vs 23.57% on
  the recent 100k window and OSPEAD 23.54%). PAVA raw attack is 67–80%.
- **Not purely sampling noise:** observed-vs-decoy CDF differences are far
  larger than binomial error, so either real-spend age behavior changed across
  mainnet windows and/or nonstandard decoy components vary by period. Direct
  Patra-Sen assumes all decoys are wallet2 gamma; BJR component decomposition
  is needed per window.
- **Beta2 smoothing is unstable at 30k rings:** two of four windows have poor
  Beta2 fits (SSE 3.9–4.6 vs 0.31–0.90 for the others); the parametric fit can
  latch onto PAVA plateaus.
- **Consequence:** the single-window 23.573% / 4.242 match to OSPEAD 23.54 /
  4.20 may be window-specific. The stressnet `A_inf=195` and mainnet stand-in
  `A_inf=9,069` absolute floors remain provisional/prior-driven; do not claim
  a time-validated `f_S` yet.

## 100k-ring follow-up (2026-12-30)

Collected 100k rings per window for the four windows (`w3750`, `w3550`,
`w3350`, `w3150`) and ran both direct Patra-Sen + Beta2 and two-pass BJR
(`K=4, II=10`) + Patra-Sen + Beta2 per window.

| window | direct Beta2 MAP | direct tail `>0.8` | BJR Beta2 MAP | BJR tail `>0.8` | BJR mixing note |
|---|---:|---:|---:|---:|---|
| recent100k (old decoy tip; invalid) | 23.573%* | 16.7% | 22.527%* | 0.014% | old decoy |
| recent100k (corrected decoy tip) | **15.335%** | 36.1% | — | — | decoy at 3,822,910 |
| w3750 | **40.389%** | 38.8% | **56.719%** | 15.35% | 4th component 2.9% |
| w3550 | **17.012%** | 7.4% | **37.585%** | 6.56% | 4th component -0.36% |
| w3350 | **27.905%** | 2.3% | **40.843%** | 0.00% | 4th component -0.26% |
| w3150 | **18.179%** | 27.9% | **21.019%** | 19.29% | BJR selected component 4 (0.817) |

Findings:

- **The variation is not 30k sampling noise:** w3750 direct Beta2 is stable
  from 30k to 100k (`40.338% -> 40.389%`), and the other 100k windows still
  spread 17.0–40.4%.
- **BJR and direct disagree substantially on every window:** +16.3 pp
  (w3750), +20.6 pp (w3550), +12.9 pp (w3350), +2.8 pp (w3150). Tail mass
  also differs sharply (e.g. w3350 2.3% direct vs 0% BJR; w3750 38.8% vs
  15.4%).
- **BJR component fits are unstable:** negative fourth mixing components on
  w3550/w3350, a 2.9% fourth component on w3750, and w3150 selects a different
  component (0.817) as dominant.
- **Direct Beta2 fits are poor on two windows:** SSE 3.46 (w3550) and 3.51
  (w3350) vs 0.33–1.52 on others; the Beta2 smoothing is not a robust
  time-series estimator at this shape.
- **Conclusion:** the single-window 23.573% match to OSPEAD is not
  time-validated. Both direct and BJR estimates vary strongly across mainnet
  windows; the stressnet A_inf=195 and mainnet stand-in A_inf=9,069 absolute
  floors remain provisional/prior-driven.

## Next work

- Obtain OSPEAD's aggregate artifact or a weekly methodology reference; this
  is the cleanest way to separate real temporal variation from decoy-model
  components.
- Use a more robust monotone/parametric estimator than 2-component Beta on
  noisy PAVA, and investigate why BJR component mixing is unstable across
  windows (nonstandard decoy wallets? output-distribution changes?).
- Do not treat any single-window f_S as time-valid for absolute anonymity
  claims.

## Files

- `results/multi_window_validation.csv` — 30k summary table
- `results/multi_window_validation_100k.csv` — 100k direct/BJR summary table
- `results/direct_pava_w3750.csv`, `w3550`, `w3350`, `w3150` — 30k PAVA CDFs
- `results/direct_pava_w*_100k.csv` — 100k PAVA CDFs
- `results/fs_smooth_w*_bjr100k.csv` — 100k BJR curves
- `scripts/ring_age_fast.py` — fast extractor (rct-offset bisect)
- `scripts/window_direct.py`, `scripts/window_prep.py` — per-window direct Patra-Sen/PAVA and BJR input prep
- `scripts/run_windows100k.sh`, `scripts/run_bjr_window.R`,
  `scripts/run_window_bjr_queue.sh` — 100k extraction/BJR pipeline
- `scripts/fit_window.R`, `scripts/eval_window.py` — Beta2 fit and MAP eval
