# FCMP++ transition privacy

Independent research on Monero's ring-to-FCMP++ transition: what anonymity looks
like during the adoption ramp, and what the per-transaction `reference_block`
anchor reveals.

Status: preliminary / in progress (2026-12-28).

Public discussion:
- [seraphis-migration/monero#512](https://github.com/seraphis-migration/monero/issues/512) — `reference_block` shared-anchor linkability (actor attribution unverified)
- [seraphis-migration/monero#495](https://github.com/seraphis-migration/monero/issues/495) — stressnet measurements
- [MAGIC Monero Fund application #52](https://github.com/MAGICGrants/Monero-Fund/issues/52) — funding application for this work

## Findings in brief

- **No spent-output-age leak in FCMP++.** The wallet sets
  `reference_block = n_tree_synced_blocks - 1`, independent of which output is
  spent. The ring-era spend-age/decoy analysis has no FCMP++ analogue.
- **`reference_block` is a build-time metadata field.** Transactions built
  against one tree snapshot share the same anchor. Grouping by it recovers
  coherent, internally uniform clusters, but **actor attribution is not
  confirmed**: a shared anchor can also come from independent spam/ordinary
  txs built at the same public tip or waiting through slow blocks, a full
  mempool, or fee ordering. Across the full post-fork collection (762,381 FCMP
  txs, 8,590 blocks), one shared anchor links 11,004 txs over 27 blocks
  (1-in/2-out early cluster); the largest 2-in/16-out cluster links 4,096 txs
  over 90 blocks. 4.26% start with an anchor >2 blocks stale, while 22.2% have
  G>2 from mempool/mining spread (not proof of batch broadcast). In an
  idealized replay assuming immediate inclusion (`R'=T-1`), re-anchoring
  removes cross-block shared-`R` clusters (0% vs 97.2% status quo), but that is
  an upper bound; under congestion, independent txs still share the public tip
  and can wait many blocks. Jitter fragments the largest cluster but creates
  pervasive cross-block collisions; capping reuse at K txs caps the largest
  linked chunk at K. A fee/slow-block test (`16-mempool-fee-test.md`) finds
  high-G txs are higher-fee and spans are uncorrelated with slow/full blocks;
  early 1-in/2-out clusters sit in extremely full equal-fee blocks (capacity /
  equal-fee spillover possible), while the 2-in/16-out `R=3,105,584` cluster is
  not explained by congestion. Actor attribution remains unverified. See
  `15-actor-mempool-caveat.md`.
- **Wallet refresh behavior.** `wallet-rpc` defaults to a 20 s auto-refresh,
  `wallet-cli` to 90 s; the transaction builder uses the cached tree tip.
  Simulation: default intervals alone rarely cluster ordinary low-rate sends,
  while batch builders, exchange withdrawals, and offline signers share the
  anchor by construction.
- **Transition anonymity bracket.** Applying the effective-vs-nominal anonymity
  metric (Möser et al. 2018 / OSPEAD lens) to FCMP. On the beta stressnet
  (`N_t = 9,489,139` outputs), with a locally calibrated `f_S` (BJR +
  Patra-Sen + 2-component Beta fit; MAP 23.57% vs OSPEAD 23.54%), the realistic
  guessing effective set is ~195 outputs (`rho ~ 48,729`); the upgrade-oracle
  gap is ~2.47x at 0.1% adoption and collapses to ~1.20x at 20%. Under the
  earlier wallet2 gamma stand-in the floor was ~1,182 outputs (`rho ~ 8,026`)
  and the gap ~4.1x at 0.1%. On the mainnet ring-era stand-in with the calibrated
  `f_S`: `A_inf = 9,069` (`rho = 18,871`), gap `1.50x` at 0.1%. The absolute
  floor remains prior-driven and stressnet-specific. Validation: BJR100k + 16
  bootstrap replicates give Beta2 MAP **22.93% ± 0.65** (range 21.91–24.06),
  consistent with OSPEAD 23.54% but still low because BJR clips the tail; the
  direct fit remains preferred (23.573%). BJR K/II sensitivity spans 15.6–30.2%
  (K=4 II variants 21.0–24.1%); high K/II gives negative mixing and K4 II5
  matches the MAP gate only by still clipping the tail. **Caveat:** 30k-window
  validation gave Beta2 MAP 10.8–40.3%; 100k-window follow-up gives direct
  Beta2 MAP 17.0–40.4% and BJR Beta2 21.0–56.7% with unstable mixing;
  single-window calibration is not yet time-validated.
- **Stressnet cost measurements.** FCMP++ 2-in/2-out transaction ~8,765 B
  (~4.0x CLSAG+BP+), cold verification ~49 ms, wallet scan ~0.059 ms/tx.

## Caveats

- Beta stressnet with spam-like traffic; actor attribution is unverified: the
  mechanism generalizes, the prevalence does not.
- Mainnet FCMP++ is not live yet. Stressnet numbers are not mainnet
  predictions; the ring-era mainnet stand-in is a shape proxy only.
- The effective-anonymity method is published prior art. This is an empirical
  application, tooling, and wallet-behavior analysis, not a novel attack or a
  fund-loss vulnerability.

## Layout

- `notes/01-reference-block-linkability.md` — G distribution and shared-R batches
- `notes/02-wallet-refresh-behavior.md` — refresh intervals, code refs, simulation
- `notes/03-migration-anonymity.md` — transition anonymity model and bracket
- `notes/04-stressnet-measurements.md` — size / verification / scan measurements
- `notes/05-stressnet-migration-result.md` — stressnet `migration_rho` result
- `notes/06-stressnet-wallet-live-experiment.md` — live wallet2 `reference_block` sharing / refresh
- `notes/07-fs-calibration-status.md` — `f_S` calibration status and OSPEAD artifact request
- `notes/08-bjr-parametric-fit.md` — BJR + Patra-Sen + parametric `f_S` calibration and calibrated stressnet bracket
- `notes/09-large-g-measurement.md` — 35,267-tx `reference_block`/`G` measurement and batch decomposition
- `notes/10-m1-report.md` — consolidated M1 report: calibrated `f_S`, stressnet/mainnet brackets, prior sensitivity, G measurement
- `notes/11-anchor-policy-mitigation.md` — anchor-policy mitigation replay and wallet guidance
- `notes/12-m2-report.md` — consolidated M2 report: wallet refresh, live experiment, mitigation, wallet guidance
- `notes/13-wallet2-mitigation-proposal.md` — wallet2 batch/offline mitigation options (per-tx refresh not default)
- `notes/14-multiwindow-validation.md` — preliminary multi-window `f_S` validation (negative/variance result)
- `notes/15-actor-mempool-caveat.md` — correction: actor attribution, mempool dwell, mitigation caveats
- `notes/16-mempool-fee-test.md` — fee / slow-block / full-block test of shared-anchor spans
- `scripts/` — stdlib-only tools
- `results/` — CSV and run outputs

## License

Text and notes: CC BY 4.0. Code: MIT (see `LICENSE`).

Not affiliated with the Monero Project, MRL, or MAGIC Grants.
