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
- **Transition anonymity bracket (provisional).** Applying the effective-vs-nominal
  anonymity metric (Möser et al. 2018 / OSPEAD lens) to FCMP. The `f_S`
  calibration is **not time-validated**: 100k-ring mainnet windows give direct
  Beta2 MAP **17.0–40.4%** and BJR Beta2 **21.0–56.7%** with unstable mixing;
  the earlier recent100k **23.57%** OSPEAD match and `A_inf=195` / `9,069`
  floors were an artifact of using decoy samples at tip 3,838,073 instead of
  the ring window's tip 3,822,910 (corrected recent100k direct Beta2 15.335%,
  smooth 22.582%; see `notes/17-fs-bootstrap-uncertainty.md`). Across the four
  correct 100k windows, the stressnet realistic `A_inf` range is **55–326**
  (`rho` 29,094–172,375), with oracle gap **1.35x–9.30x** at 0.1% adoption.
  Under the gamma stand-in the floor is 1,182 (`rho` 8,026), gap ~4.1x at 0.1%.
  Smoothed-PAVA propagation gives stressnet `A_inf` **45.8–2,089.5** and
  mainnet ring-era stand-in **4,525–49,628** across the five windows, with
  oracle gaps 1.12–7.93x / 1.19–2.28x at 0.1%. Absolute floors remain
  prior-driven, window-dependent, and provisional; do not report a single
  validated floor.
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
- `notes/14-multiwindow-validation.md` — multi-window `f_S` validation (negative/variance + decoy-tip correction)
- `notes/15-actor-mempool-caveat.md` — correction: actor attribution, mempool dwell, mitigation caveats
- `notes/16-mempool-fee-test.md` — fee / slow-block / full-block test of shared-anchor spans
- `notes/17-fs-bootstrap-uncertainty.md` — bootstrap within/between-window variance + decoy-tip bug correction
- `notes/18-smooth-pava-range.md` — smoothed-PAVA stressnet/mainnet bracket ranges
- `notes/19-recap.md` — accessible project recap and current status
- `scripts/` — stdlib-only tools
- `results/` — CSV and run outputs

## License

Text and notes: CC BY 4.0. Code: MIT (see `LICENSE`).

Not affiliated with the Monero Project, MRL, or MAGIC Grants.
