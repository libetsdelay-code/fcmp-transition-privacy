# Multi-window `f_S` validation (preliminary)

**Date:** 2026-12-30
**Goal:** test whether the single-window direct Patra-Sen + Beta2 calibration
(`23.573% / 4.242` on the 100k-ring recent window) is stable across mainnet
windows.
**Status:** preliminary / negative result — 30k-ring windows show large
variation and unstable Beta2 smoothing; the single-window calibration should
not be treated as a time-stable `f_S`.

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
| recent100k | 100,002 | 66.96% | 17.3% | **23.573%** | 4.242 | 16.7% | 2.54 |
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

## Next work

- Collect 100k rings per window (same size as the recent sample) for at least
  3–4 windows; 30k is insufficient for stable Beta2 smoothing.
- Run BJR + Patra-Sen per window (or obtain OSPEAD's aggregate artifact) to
  separate real temporal variation from nonstandard-decoy components.
- Keep OSPEAD issue #2 open for the aggregate `nonparametric-real-spend.qs`.

## Files

- `results/multi_window_validation.csv` — summary table
- `results/direct_pava_w3750.csv`, `w3550`, `w3350`, `w3150` — PAVA CDFs
- `scripts/ring_age_fast.py` — fast extractor (rct-offset bisect)
- `scripts/window_direct.py` — per-window direct Patra-Sen/PAVA
- `scripts/fit_window.R`, `scripts/eval_window.py` — Beta2 fit and MAP eval
