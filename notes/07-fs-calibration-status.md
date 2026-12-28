# Status of `f_S` calibration against OSPEAD

**Date:** 2026-12-28

The migration-anonymity bracket (`05-stressnet-migration-result.md`) currently
uses the wallet2 log-time gamma as a stand-in prior. The next milestone is a
validated real-spend age distribution `f_S`; this note records where that
stands.

## What was checked

- Cloned `github.com/Rucknium/OSPEAD` (public, CCS milestone 1–2).
- The HackerOne `output_age_data.csv` is the 2021 ring-size-11 dataset
  (`alpha = 10/11` in `RRA-Monte-Carlo.R`), not the ring-16 Milestone 2
  estimate. Applying ring-16 Patra-Sen to it is invalid.
- `gen.old.new.dsa.distributions()` in `decoyanalysis/R/monte-carlo.R` embeds a
  `real.spend.cdf.points` table, but it is the Litecoin simulation distribution
  used by the "Successful Simulation" chapter, not Monero's `f_S`.
- The aggregate Monero nonparametric real-spend PMF
  (`results/results-01/nonparametric-real-spend.qs`) is not committed in the
  repository; only the weekly animation PNGs and Quarto code are present.
- The supplementary-data URL in the README
  (`https://rucknium.me/html/OSPEAD-milestone-II-supplementary-data.tar.xz`)
  times out from this host.
- Ran Patra-Sen on our own ring-16 sample (`rings_100k.csv`, 1.6M ring members,
  mainnet node): the MAP-decoder calibration estimate is very sensitive to
  support choice:
  - 101 decoy-quantile bins: 35.6% (naive 25.8%)
  - more bins: 51–63%
  - continuous interpolation: ~10.9%
  - OSPEAD published baseline: 23.54% / effective ring 4.20
  This matches the earlier conclusion that Patra-Sen alone (without the BJR
  multi-component decomposition, parametric smoothing and anomaly-week
  exclusion) is not a substitute for the validated artifact.

## Action taken

Opened an issue asking for the location of the aggregate `f_S` /
`nonparametric-real-spend.qs`:
https://github.com/Rucknium/OSPEAD/issues/2

## Consequence for the bracket

The stressnet result in `05-stressnet-migration-result.md` is therefore
reported under the gamma stand-in prior, with the absolute floor flagged as
prior-driven. The oracle/realistic gap was robust to the prior in the mainnet
stand-in run (gamma vs provisional `f_S`: ~1.77x vs ~2.05x at 0.1% adoption,
both collapsing within a few percent), but the absolute `A_inf` should be
updated once the validated `f_S` is available.

## Update (2026-12-28, later)

Completed a local BJR (30k rings, K=4, two passes) + Patra-Sen + 2-component
Beta parametric fit; the direct Patra-Sen + PAVA path preserves the heavy tail
that the 30k BJR estimate clips. Calibrated MAP success is **23.573% /
effective ring 4.242** vs OSPEAD's published **23.540% / 4.20**. The resulting
stressnet bracket is `A_inf_real = 195`, `rho_real = 48,729` (vs gamma
`1,182 / 8,026`), with oracle/realistic ratio `2.47x` at 0.1% adoption. Details,
caveats, and files: `08-bjr-parametric-fit.md` and
`results/rho_stressnet_fS_direct.csv`. OSPEAD issue #2 remains open; the
aggregate `f_S` artifact is still not available from the OSPEAD repo.
