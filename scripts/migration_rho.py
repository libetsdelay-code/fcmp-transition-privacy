#!/usr/bin/env python3
"""
migration_rho.py -- Experiment step 1 of the FCMP++ migration privacy study.

Computes the effective-vs-nominal anonymity collapse rho(t) of an early FCMP++
spend across a simulated adoption sweep a(t), for the two bracketing adversaries
defined in the research proposal (Appendix A / effective_anonymity.py):

  - REALISTIC : public data only; upgrade-eligibility epsilon is a flat prior
                (same for every output) -> posterior = pi_age over the whole set.
  - UPGRADE-ORACLE (recency model): the adversary knows the upgraded-wallet set.
                Early in the ramp an upgraded wallet can only spend outputs it
                received *after* upgrading, i.e. the most-recent a(t) fraction of
                the output set. epsilon(o) in {0,1}; posterior restricted to the
                youngest a*N_t outputs.

Metrics (per adoption point a):
    N_t      nominal anonymity set = all unlocked outputs at the reference block
    beta     = max single-output posterior mass
    A_inf    = 1/beta   (guessing effective set; calibrates 1:1 to OSPEAD)
    rho      = N_t * beta = A_nom / A_inf   (collapse factor; 1 = none)

The nominal set and its age distribution come from the node's
get_output_distribution (per-height output counts). pi_age is the population
real-spend-age prior; two forms are provided:
    uniform             -> clean analytic baseline (rho_realistic==1, rho_oracle==1/a)
    gamma  (wallet2)    -> log-time Gamma(19.28, 1/1.61), the current spend-age shape

NOTE (honesty, per the proposal): under FCMP++ the membership proof HIDES the
spent output's age, so pi_age is a *population prior* over which output is spent,
never per-tx leakage. The migration effect lives in epsilon, not pi_age.

Run modes:
  --self-test            analytic validation, no node (checks rho invariants)
  --rpc URL [--out CSV]  fetch the real output distribution and compute the curves

Stdlib only. For the stressnet, run against a synced stressnet node's RPC
(e.g. --rpc http://127.0.0.1:28081).
"""

import argparse, bisect, json, math, sys, time, urllib.request
from array import array

DIFFICULTY_TARGET_V2 = 120
SPENDABLE_AGE = 10
GAMMA_SHAPE = 19.28
GAMMA_RATE = 1.61                 # wallet2 log-time Gamma rate (scale = 1/1.61)
RCT_ACTIVATION_MAINNET = 1220516  # only used when fetching mainnet as a stand-in
ADOPTION_SWEEP = [0.001, 0.002, 0.005, 0.01, 0.02, 0.05, 0.1, 0.2, 0.5, 1.0]


# ---------- pi_age priors ----------
def pi_uniform(age):
    return 1.0


_LGAMMA_K = math.lgamma(GAMMA_SHAPE)
def pi_gamma_logtime(age):
    """Density over age (blocks) induced by wallet2's log-time Gamma spend model.
    log(t_sec) ~ Gamma(shape, scale=1/rate); t_sec = age*DIFFICULTY_TARGET_V2.
    pi(age) ∝ gammapdf(log(t); k, rate) / age   (constants drop in normalisation)."""
    if age < 1:
        age = 1
    t = age * DIFFICULTY_TARGET_V2
    y = math.log(t)
    if y <= 0:
        return 0.0
    # gamma pdf in y with shape k, rate r:  r^k y^{k-1} e^{-r y} / Gamma(k)
    log_pdf = GAMMA_SHAPE * math.log(GAMMA_RATE) + (GAMMA_SHAPE - 1) * math.log(y) - GAMMA_RATE * y - _LGAMMA_K
    return math.exp(log_pdf) / age


PRIORS = {"uniform": pi_uniform, "gamma": pi_gamma_logtime}


def make_csv_prior(path, pmf_col="fS_pmf", age_col="age_blocks"):
    """Build a pi_age(age) density from a CSV holding a PMF over an age grid
    (e.g. the estimated real-spend distribution f_S). PMF mass is converted to a
    per-output DENSITY by dividing by the age-bin width, then interpolated
    linearly in log-age. Used to test sensitivity of the rho(t) bracket to the
    choice of spend-age prior."""
    import csv as _csv
    agg = {}
    with open(path, newline="") as fh:
        r = _csv.DictReader(fh)
        for row in r:
            a = int(float(row[age_col]))
            if a < 1:
                a = 1
            agg[a] = agg.get(a, 0.0) + float(row[pmf_col])
    ages = sorted(agg)
    pmf = [agg[a] for a in ages]
    n = len(ages)
    # age-bin widths (central differences), >=1
    width = []
    for i in range(n):
        lo = ages[i - 1] if i > 0 else ages[i]
        hi = ages[i + 1] if i < n - 1 else ages[i]
        w = (hi - lo) / 2.0
        width.append(w if w >= 1 else 1.0)
    dens = [pmf[i] / width[i] for i in range(n)]
    la = [math.log(a) for a in ages]

    def pi(age):
        if age < 1:
            age = 1
        x = math.log(age)
        if x <= la[0]:
            return dens[0]
        if x >= la[-1]:
            return dens[-1]
        j = bisect.bisect_right(la, x)
        x0, x1 = la[j - 1], la[j]
        d0, d1 = dens[j - 1], dens[j]
        t = (x - x0) / (x1 - x0) if x1 > x0 else 0.0
        return d0 + t * (d1 - d0)

    return pi


# ---------- core metric over height-grouped outputs ----------
def rho_for_adoption(ages, counts, pi, a):
    """ages[i], counts[i] = per-group age (blocks, ascending) and output count.
    Returns (metrics_realistic, metrics_oracle) dicts for adoption fraction a.
    Oracle = recency model: eligible = youngest a*N outputs (smallest ages)."""
    N = sum(counts)
    w = [pi(ages[i]) for i in range(len(ages))]

    # ---- realistic: epsilon flat -> posterior ∝ w over all groups ----
    Z = sum(counts[i] * w[i] for i in range(len(ages)))
    wmax = max((w[i] for i in range(len(ages)) if counts[i] > 0), default=0.0)
    beta_r = wmax / Z if Z > 0 else 0.0
    mr = _pack(N, beta_r)

    # ---- oracle (recency): eligible = youngest a*N outputs ----
    target = a * N
    acc = 0.0
    elig = []  # indices (ages ascending == youngest first)
    for i in range(len(ages)):           # ages ascending -> youngest first
        if acc >= target:
            break
        elig.append(i)
        acc += counts[i]
    Zo = sum(counts[i] * w[i] for i in elig)
    wmaxo = max((w[i] for i in elig if counts[i] > 0), default=0.0)
    beta_o = wmaxo / Zo if Zo > 0 else 0.0
    mo = _pack(N, beta_o)
    mo["n_eligible"] = int(round(acc))
    return mr, mo


def _pack(N, beta):
    return {"N": N, "beta": beta,
            "A_inf": (1.0 / beta if beta > 0 else float("inf")),
            "rho": N * beta}


# ---------- node fetch ----------
def _post(url, payload, timeout=180, retries=5):
    data = json.dumps(payload).encode()
    last = None
    for k in range(retries):
        try:
            req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read().decode())
        except Exception as e:
            last = e; time.sleep(1 + k)
    raise RuntimeError(f"RPC failed: {last}")


def fetch_birth_counts(rpc, from_h, window=400000):
    tip = _post(rpc + "/json_rpc", {"jsonrpc": "2.0", "id": "0", "method": "get_info"})["result"]["height"] - 1
    cum = array("Q")
    start = from_h
    while start <= tip:
        to = min(start + window - 1, tip)
        res = _post(rpc + "/json_rpc",
            {"jsonrpc": "2.0", "id": "0", "method": "get_output_distribution",
             "params": {"amounts": [0], "from_height": start, "to_height": to,
                        "cumulative": True, "binary": False}})
        if "result" not in res:
            raise RuntimeError(res.get("error"))
        cum.extend(res["result"]["distributions"][0]["distribution"])
        print(f"  .. {start}..{to} ({len(cum)} heights)", file=sys.stderr)
        start = to + 1
    return tip, from_h, cum  # cum[k] = cumulative outputs through height from_h+k


def birth_counts_to_groups(tip, from_h, cum):
    """Per-height output counts -> (ages ascending, counts). Only unlocked outputs
    (born at height <= tip - SPENDABLE_AGE) are in the nominal set."""
    last_unlocked_h = tip - SPENDABLE_AGE
    ages = []; counts = []
    prev = 0
    for k in range(len(cum)):
        h = from_h + k
        c = cum[k] - prev
        prev = cum[k]
        if h > last_unlocked_h or c <= 0:
            continue
        ages.append(tip - h)       # age in blocks
        counts.append(c)
    # ages are currently DESCENDING in h -> ascending in age already (h ascending => age descending!)
    # h ascending => age = tip-h DESCENDING; reverse to make ages ascending (youngest first)
    ages.reverse(); counts.reverse()
    return ages, counts


# ---------- self test ----------
def self_test():
    close = lambda x, y: abs(x - y) < 1e-6
    # synthetic uniform births: 1 output at each of N distinct ages
    N = 100000
    ages = list(range(SPENDABLE_AGE, SPENDABLE_AGE + N))   # ascending
    counts = [1] * N
    ok = 0
    for a in (0.01, 0.05, 0.1, 0.5, 1.0):
        mr, mo = rho_for_adoption(ages, counts, pi_uniform, a)
        assert close(mr["rho"], 1.0), f"uniform realistic rho!=1 (a={a}): {mr['rho']}"
        assert close(mo["rho"], 1.0 / a), f"uniform oracle rho!=1/a (a={a}): {mo['rho']} vs {1/a}"
        assert close(mr["A_inf"], N), f"uniform realistic A_inf!=N: {mr['A_inf']}"
        assert abs(mo["A_inf"] - a * N) < 2, f"uniform oracle A_inf!=a*N: {mo['A_inf']} vs {a*N}"
        ok += 4
    # gamma prior: realistic must show SOME collapse (rho>1) because age-weighting concentrates
    mr, mo = rho_for_adoption(ages, counts, pi_gamma_logtime, 0.05)
    assert mr["rho"] > 1.0, f"gamma realistic rho should exceed 1, got {mr['rho']}"
    assert mo["rho"] >= mr["rho"], f"oracle must be >= realistic collapse ({mo['rho']} vs {mr['rho']})"
    ok += 2
    print(f"self-test: all {ok} assertions PASSED")
    # show the shape it will produce
    print("\n# illustrative curve on synthetic uniform-birth set (N=%d), gamma pi_age:" % N)
    _print_table(ages, counts, pi_gamma_logtime)


def _print_table(ages, counts, pi):
    N = sum(counts)
    print(f"{'a(t)':>7}{'N_t':>12}{'A_inf_real':>12}{'rho_real':>10}{'A_inf_orac':>12}{'rho_orac':>10}{'n_elig':>12}")
    for a in ADOPTION_SWEEP:
        mr, mo = rho_for_adoption(ages, counts, pi, a)
        print(f"{a:>7.3f}{N:>12}{mr['A_inf']:>12.0f}{mr['rho']:>10.2f}"
              f"{mo['A_inf']:>12.0f}{mo['rho']:>10.1f}{mo.get('n_eligible',0):>12}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--rpc", default=None)
    ap.add_argument("--from-height", type=int, default=0, help="first height to fetch (0=genesis; use RCT activation for mainnet)")
    ap.add_argument("--prior", choices=list(PRIORS), default="gamma")
    ap.add_argument("--prior-csv", default=None, help="CSV with age_blocks,fS_pmf -> use f_S as pi_age (overrides --prior)")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    if args.self_test or not args.rpc:
        self_test()
        if not args.rpc:
            return

    print(f"# fetching output distribution from {args.rpc} ...", file=sys.stderr)
    tip, from_h, cum = fetch_birth_counts(args.rpc, args.from_height)
    ages, counts = birth_counts_to_groups(tip, from_h, cum)
    N = sum(counts)
    print(f"# tip {tip}, nominal set N_t = {N} outputs across {len(ages)} ages "
          f"(youngest {ages[0]} blk, oldest {ages[-1]} blk)", file=sys.stderr)
    if args.prior_csv:
        pi = make_csv_prior(args.prior_csv)
        label = f"f_S from {args.prior_csv}"
    else:
        pi = PRIORS[args.prior]
        label = args.prior
    print(f"\n## rho(t) bracket  [pi_age = {label}]")
    _print_table(ages, counts, pi)
    if args.out:
        import csv
        with open(args.out, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["adoption_a", "N_t", "A_inf_realistic", "rho_realistic",
                        "A_inf_oracle", "rho_oracle", "n_eligible"])
            for a in ADOPTION_SWEEP:
                mr, mo = rho_for_adoption(ages, counts, pi, a)
                w.writerow([a, N, f"{mr['A_inf']:.1f}", f"{mr['rho']:.4f}",
                            f"{mo['A_inf']:.1f}", f"{mo['rho']:.4f}", mo.get("n_eligible", 0)])
        print(f"\n# wrote {args.out}", file=sys.stderr)


if __name__ == "__main__":
    main()
