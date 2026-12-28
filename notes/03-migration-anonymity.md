# FCMP++ transition: an effective-vs-nominal anonymity bracket

*Draft technical note — 2026-12-24. Framed as a question for MRL / Rucknium, not a claim of a new result. Repo-local; not posted anywhere.*

## TL;DR

FCMP++ replaces the 16-member ring with a membership proof over the whole output
set (~170M outputs today). The headline is "1-of-170M," but the *effective*
anonymity against an adversary holding a real-spend-age prior is much smaller —
this is the Möser et al. (PETS 2018) "effective-untraceability" idea / the OSPEAD
lens, applied to the full-chain set instead of a ring. I wrote a small stdlib
tool to put a **bracket** on it across an adoption ramp, with two adversaries:

- **realistic** — public data only; upgrade-eligibility is a flat prior; posterior
  = the spend-age prior over the whole set.
- **upgrade-oracle (recency model)** — adversary knows the upgraded-wallet set;
  early in the ramp an upgraded wallet can only spend the most-recent `a(t)`
  fraction of outputs (received after upgrading).

**Two findings, one robust and one not:**

1. **The upgrade-oracle gap is modest and short-lived (~1.8–2.0× at 0.1% adoption,
   gone within a few percent), and this is robust to the choice of spend-age prior.**
   Structural reason: the age-prior already concentrates the posterior onto
   recently-received outputs — exactly where post-upgrade eligibility sits — so
   knowing the upgraded set adds little. *Reassuring: the transition does not seem
   to open a large oracle-exploitable window.*
2. **The absolute effective-anonymity floor is heavily prior-driven** (it moved ~7×
   between two priors I tried), so any absolute number here is only as good as the
   `f_S` fed in. I do **not** have a validated `f_S`.

This note is a first-pass bracket on stand-in data, offered to check whether the
framing matches MRL's thinking and to ask about calibrating against a real `f_S`.

## Prior art (so this is honestly positioned)

- Möser, Soska, Heilman, et al., *An Empirical Analysis of Traceability in the
  Monero Blockchain*, PoPETs 2018 — defines an effective-untraceability set that
  discounts members more likely to be the real spend; showed pre-2017 age-blind
  decoy sampling was identifiable. The metric below is that idea.
- Rucknium, OSPEAD — the modern MAP-decoder / spend-age estimation framework.
- Rucknium's 18-block-reorg post notes FCMP "would shrink what age-based decoy
  statistics can reveal" — i.e. the effect's direction is already understood; what
  I haven't found published is a *quantified* effective-anonymity bracket for the
  FCMP transition specifically.

I'm treating the method as established and only contributing a provisional
measurement + the transition-period framing.

## Model

Nominal set `O_t` = all unlocked outputs at the spend's reference block, `N_t = |O_t|`.
Per-output posterior weight `w(o) = π_age(age(o)) · ε(o)`. Metrics:

| symbol | meaning |
|---|---|
| `β` | max single-output posterior mass = `max_o w(o) / Σ w` |
| `A_inf` | `1/β` — min-entropy ("best single guess") effective set |
| `ρ` | `N_t · β` = `A_nom / A_inf` — collapse factor (1 = none) |

- **realistic:** `ε ≡ const` → posterior ∝ `π_age` over all of `O_t`.
- **upgrade-oracle:** `ε(o) ∈ {0,1}`; eligible = youngest `a·N_t` outputs (one model
  of "received after upgrading"). Posterior restricted to the eligible set.
- `π_age`: either the wallet2 decoy gamma (shape 19.28, rate 1.61, log-time) as a
  stand-in, or an estimated real-spend `f_S` supplied as a PMF.

Metric choice is min-entropy (worst-case single guess); this is deliberately
conservative and is **not** directly comparable to OSPEAD's effective-ring number.

## Data & method

`migration_rho.py` (stdlib, in this repo). Nominal set and its age distribution
come from `get_output_distribution([0], cumulative)`. **Stand-in caveat:** I ran it
on the **mainnet** (ring-era) output distribution as a *shape* proxy — not the
FCMP stressnet chain — at tip 3,835,10x, `N_t ≈ 1.709e8` across ~2.61M ages.
Two priors: the decoy gamma, and a *provisional, known-imperfect* isotonic `f_S`
I estimated separately (see caveats).

## Results

**π_age = decoy gamma** (`N_t = 170,860,907`):

| adoption a | A_inf realistic | ρ realistic | A_inf oracle | ρ oracle | oracle/realistic |
|---|---|---|---|---|---|
| 0.001 | 37,131 | 4,602 | 20,954 | 8,154 | 1.77× |
| 0.01  | 37,131 | 4,602 | 30,888 | 5,532 | 1.20× |
| 0.05  | 37,131 | 4,602 | 34,856 | 4,902 | 1.07× |
| 0.20  | 37,131 | 4,602 | 36,385 | 4,696 | 1.02× |
| 1.00  | 37,131 | 4,602 | 37,131 | 4,602 | 1.00× |

**π_age = provisional f_S** (`N_t = 170,861,206`):

| adoption a | A_inf realistic | ρ realistic | A_inf oracle | ρ oracle | oracle/realistic |
|---|---|---|---|---|---|
| 0.001 | 5,473 | 31,216 | 2,670 | 64,002 | 2.05× |
| 0.01  | 5,473 | 31,216 | 4,153 | 41,144 | 1.32× |
| 0.05  | 5,473 | 31,216 | 4,502 | 37,952 | 1.22× |
| 0.20  | 5,473 | 31,216 | 5,061 | 33,759 | 1.08× |
| 1.00  | 5,473 | 31,216 | 5,473 | 31,216 | 1.00× |

**Read:** the *absolute* floor (A_inf realistic) moved 37k → 5.5k between the two
priors (prior-driven), but the *oracle/realistic* ratio is ~1.8–2.0× at 0.1%
adoption and collapses to 1× within a few percent under **both** priors. Even the
worst cell (~2,670) is enormous next to ring-sig's effective ~4; the transition's
marginal oracle cost is small.

### Update: calibrated `f_S` (2026-12-28)

Re-ran the mainnet ring-era stand-in with the calibrated direct-Beta `f_S` from
`08-bjr-parametric-fit.md` (tip 3,838,114, `N_t = 171,134,043`): realistic
`A_inf = 9,068.8` (`rho = 18,870.6`), oracle `A_inf = 6,059.0` at 0.1%
adoption (`rho = 28,244.5`), gap **1.50x** at 0.1%, 1.17x at 1%, 1.08x at 20%,
1.00x at 100%. This replaces the provisional `f_S` column above for the current
best estimate; the gamma column remains as the decoy-prior comparison. See
`10-m1-report.md` for the consolidated M1 result and prior-sensitivity table.

## Honest caveats

1. **Stand-in data:** mainnet ring-era output ages, not the FCMP stressnet chain.
   A shape proxy only. (I have a stressnet node to redo this on, pending resync.)
2. **`f_S` is provisional:** my isotonic Patra-Sen estimate reproduces the OSPEAD
   *mechanics* (isotonic sits below naive on the published per-block data: 38.3% vs
   41.0% MAP success) but does **not** reach OSPEAD's 23.5% — I'm missing the BJR
   multi-wallet-component decomposition and parametric fit. So the `f_S` column is
   a *sensitivity probe*, not a calibrated result.
3. **Metric:** min-entropy `A_inf`, not Shannon / effective-ring. A different metric
   gives different (larger) numbers.
4. **Eligibility model:** "youngest `a·N`" is one guess at post-upgrade receive
   dynamics; real churn/receive behaviour differs.

## Questions for MRL / Rucknium

1. Does this effective-vs-nominal framing for the FCMP transition match how you've
   been thinking about it — or has it already been characterized somewhere I missed?
2. The load-bearing input is a validated `f_S`. **Would you be willing to share your
   estimated real-spend age distribution** (or point me at the right artifact) so the
   absolute floor is calibrated rather than bracketed? That's the one thing that
   turns this from "directionally reassuring" into a real number.
3. Is the upgrade-oracle / eligibility angle worth developing, given it comes out
   modest here? (If the gap really is ~2×, the "is there a public observable that
   closes it" question largely answers itself — negatively — which is itself useful.)
4. Metric preference: min-entropy vs Shannon vs your effective-ring convention?

## Reproduce

```
# nominal set + age distribution from any node's RPC:
python3 migration_rho.py --rpc http://127.0.0.1:18081 --from-height 1220516 \
        --prior gamma --out rho_curve.csv
# sensitivity to a supplied f_S PMF (CSV with age_blocks,fS_pmf):
python3 migration_rho.py --rpc http://127.0.0.1:18081 --from-height 1220516 \
        --prior-csv fspend_estimate.csv --out rho_curve_fS.csv
# analytic validation, no node:
python3 migration_rho.py --self-test
```
