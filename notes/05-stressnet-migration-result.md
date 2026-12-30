# FCMP++ migration anonymity on the beta stressnet

**Date:** 2026-12-28
**Node:** `seraphis-migration/monero` `v0.19.0.0-beta.3.1`, stressnet
(`--testnet`), synced at height `3,156,606`.
**Tool:** `scripts/migration_rho.py` (stdlib). Output:
`results/rho_stressnet_gamma.csv`.

## What was measured

`migration_rho.py` computes the effective-vs-nominal anonymity bracket for an
early FCMP++ spend across an adoption sweep `a(t)`, for two adversaries:

- **realistic** — public data only; upgrade-eligibility is flat; posterior =
  `pi_age` over the whole unlocked output set.
- **upgrade-oracle (recency model)** — adversary knows the upgraded set; an
  early upgraded wallet can only spend outputs received after upgrading,
  modeled as the youngest `a * N_t` outputs.

Metrics: `N_t` nominal set; `beta` max posterior mass; `A_inf = 1/beta`
(guessing effective set); `rho = N_t * beta` (collapse factor).

The output distribution was fetched from the stressnet node from height
`1,220,516` to the tip (the daemon refuses `get_output_distribution` below
that height; total unlocked outputs match `get_output_histogram`). Nominal set:
`N_t = 9,489,138` outputs across `1,936,081` ages (youngest 10 blocks, oldest
1,936,090 blocks).

## Result (prior = wallet2 log-time gamma, shape 19.28, rate 1.61)

| adoption a | N_t | A_inf realistic | rho realistic | A_inf oracle | rho oracle |
|---:|---:|---:|---:|---:|---:|
| 0.001 | 9,489,138 | 1,182 | 8,025.8 | 289 | 32,792.0 |
| 0.002 | 9,489,138 | 1,182 | 8,025.8 | 313 | 30,329.9 |
| 0.005 | 9,489,138 | 1,182 | 8,025.8 | 342 | 27,726.8 |
| 0.010 | 9,489,138 | 1,182 | 8,025.8 | 368 | 25,751.1 |
| 0.020 | 9,489,138 | 1,182 | 8,025.8 | 414 | 22,939.5 |
| 0.050 | 9,489,138 | 1,182 | 8,025.8 | 535 | 17,739.7 |
| 0.100 | 9,489,138 | 1,182 | 8,025.8 | 717 | 13,229.4 |
| 0.200 | 9,489,138 | 1,182 | 8,025.8 | 1,070 | 8,866.1 |
| 0.500 | 9,489,138 | 1,182 | 8,025.8 | 1,169 | 8,117.3 |
| 1.000 | 9,489,138 | 1,182 | 8,025.8 | 1,182 | 8,025.8 |

Oracle/realistic ratio: `4.09x` at 0.1% adoption, `3.21x` at 1%, `2.21x` at 5%,
`1.10x` at 20%, `1.00x` at 100%.

## Reading

- The nominal set is 9.49M outputs; the effective guessing set under the gamma
  prior is ~1,182 outputs (`rho` ~8,026). The upgrade-oracle gap is largest at
  very low adoption (~4.1x) and collapses as adoption rises.
- This is the stressnet chain, with a much smaller output set and different age
  distribution than mainnet (the mainnet ring-era stand-in bracket had
  `N_t = 170.9M`, `A_inf_real = 37,131` under the gamma prior; with the
  calibrated `f_S`, `N_t = 171.1M`, `A_inf_real = 9,069`, gap `1.50x` at 0.1%
  adoption). The stressnet result is not a mainnet prediction; it is the first
  measurement on an actual FCMP++ chain.
- The absolute floor is prior-driven. Replacing the gamma prior with a
  provisional `f_S` moved the mainnet stand-in floor by ~7x. A calibrated
  OSPEAD-style `f_S` (BJR + Patra-Sen + parametric fit, MAP 23.57% vs OSPEAD
  23.54%) is in `08-bjr-parametric-fit.md`: on stressnet it gives
  `A_inf_real = 195`, `rho_real = 48,729`, and oracle/realistic ratio `2.47x`
  at 0.1% adoption (vs `4.09x` under gamma). The calibrated-prior bracket is
  in `results/rho_stressnet_fS_direct.csv`; the gamma table above is retained
  for comparison.

## Caveats

- Beta stressnet with spam-like traffic; actor attribution unverified;
  mechanism generalizes, prevalence does not.
- `get_output_distribution` started at height 1,220,516 (daemon limitation);
  total outputs match the node's histogram, so the set is effectively complete.
- Min-entropy metric `A_inf`; other metrics (Shannon, OSPEAD effective ring)
  will differ.
- Eligibility model ("youngest `a*N` outputs") is one model of post-upgrade
  receive behavior.
