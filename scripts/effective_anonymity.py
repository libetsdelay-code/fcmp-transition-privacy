#!/usr/bin/env python3
"""effective_anonymity.py -- reference implementation of the M1 metric.

Implements the effective-anonymity metric defined in the FCMP++ migration
research proposal (Appendix A). Pure stdlib (math only), matching the rest of
~/monero-research.

Two layers:

1. Metrics on a posterior p over an anonymity set O (|O| = N), with true spend o*:
     beta   = max_o p(o)                      best single-guess success
     H_inf  = -log2 beta                       min-entropy
     A_inf  = 1/beta = 2^H_inf                  GUESSING effective set  (primary; calibrates to OSPEAD)
     H      = -sum p log2 p                     Shannon entropy (Serjantov-Danezis 2002)
     A_eff  = 2^H                               Shannon effective set
     rho    = A_nom / A_inf = N * beta          collapse factor (headline, vs adoption a(t))
   Invariant always: 1 <= A_inf <= A_eff <= N   (min-entropy <= Shannon entropy).

2. Posterior builder. GENERALISED weight (one form for rings AND FCMP):

     w(o)  ~  pi_age(age(o)) / q(age(o)) * eps(o) * gamma(o)

   - pi_age        real spend-age prior f_spend (OSPEAD's estimate).
   - q             the sampling density the set was drawn from.
                     * RINGS (calibration): q = f_decoy (the wallet gamma) -> w is the
                       standard ring likelihood ratio f_spend/f_decoy = the OSPEAD MAP decoder.
                     * FCMP (thesis):        q = constant (no decoy sampling) -> w reduces to
                       Appendix A's pi_age * eps * gamma over the whole-chain set.
   - eps(i)        upgrade-eligibility weight in [0,1] (the dominant migration term).
   - gamma(i)      optional extra side channel (amount / network / known-victim); default 1.

Calibration gate (Part 2, not here): feed OSPEAD's f_spend as pi_age and the gamma
f_decoy as q over real 16-member rings, and check mean(beta) ~ 0.235 / A_inf ~ 4.2.
"""
import math


# ---- layer 1: metrics on a posterior (a list of probabilities summing to 1) ----

def normalize(weights):
    s = sum(weights)
    if s <= 0:
        raise ValueError("weights sum to non-positive; posterior undefined")
    return [w / s for w in weights]


def beta(posterior):
    """Best single-guess success probability = max posterior mass."""
    return max(posterior)


def min_entropy(posterior):
    return -math.log2(beta(posterior))


def shannon_entropy(posterior):
    return -sum(p * math.log2(p) for p in posterior if p > 0.0)


def eff_set_guessing(posterior):
    """A_inf = 1/beta = 2^H_inf  (the primary, OSPEAD-comparable metric)."""
    return 1.0 / beta(posterior)


def eff_set_shannon(posterior):
    """A_eff = 2^H  (uniform posterior -> N; any concentration pulls it below)."""
    return 2.0 ** shannon_entropy(posterior)


def collapse_factor(posterior, n_nominal=None):
    """rho = A_nom / A_inf = N * beta. 1 = no degradation; large = big collapse."""
    n = len(posterior) if n_nominal is None else n_nominal
    return n * beta(posterior)


def metrics(posterior, n_nominal=None):
    """All metrics at once, as a dict."""
    n = len(posterior) if n_nominal is None else n_nominal
    return {
        "n_nominal": n,
        "beta": beta(posterior),
        "min_entropy_bits": min_entropy(posterior),
        "shannon_entropy_bits": shannon_entropy(posterior),
        "eff_set_guessing": eff_set_guessing(posterior),  # A_inf
        "eff_set_shannon": eff_set_shannon(posterior),     # A_eff
        "collapse_factor": collapse_factor(posterior, n),  # rho
    }


# ---- layer 2: build the posterior from the weight model ----

def build_posterior(ages, pi_age, sampling_density=None, eligibility=None, gamma=None):
    """Normalised posterior over a set whose members have the given `ages`.

    ages              list of member ages (blocks). i = index into it.
    pi_age(age)       -> density; real spend-age prior f_spend.
    sampling_density  q(age) -> density; f_decoy for rings, None => constant 1 (FCMP).
    eligibility       eps(i) -> [0,1]; None => 1 (every member eligible).
    gamma             gamma(i) -> weight; None => 1.
    """
    q = sampling_density or (lambda a: 1.0)
    eps = eligibility or (lambda i: 1.0)
    gam = gamma or (lambda i: 1.0)
    w = []
    for i, a in enumerate(ages):
        qa = q(a)
        if qa <= 0.0:
            w.append(0.0)  # member the sampler could never place; ratio undefined -> 0
            continue
        w.append(pi_age(a) / qa * eps(i) * gam(i))
    return normalize(w)


# ---- self-validation: analytic unit tests ----

def _tests():
    close = lambda a, b: math.isclose(a, b, rel_tol=1e-9, abs_tol=1e-12)
    passed = 0

    def check(name, cond):
        nonlocal passed
        assert cond, "FAIL: " + name
        passed += 1

    # 1. Uniform posterior over N  ->  beta=1/N, A_inf=N, H=log2 N, A_eff=N, rho=1
    for N in (2, 16, 1000):
        p = [1.0 / N] * N
        check(f"uniform beta N={N}", close(beta(p), 1.0 / N))
        check(f"uniform A_inf==N N={N}", close(eff_set_guessing(p), N))
        check(f"uniform A_eff==N N={N}", close(eff_set_shannon(p), N))
        check(f"uniform H==log2 N N={N}", close(shannon_entropy(p), math.log2(N)))
        check(f"uniform rho==1 N={N}", close(collapse_factor(p), 1.0))

    # 2. Point mass -> fully deanonymised: beta=1, A_inf=A_eff=1, H=0, rho=N
    p = [1.0, 0.0, 0.0, 0.0]
    check("pointmass beta==1", close(beta(p), 1.0))
    check("pointmass A_inf==1", close(eff_set_guessing(p), 1.0))
    check("pointmass A_eff==1", close(eff_set_shannon(p), 1.0))
    check("pointmass H==0", close(shannon_entropy(p), 0.0))
    check("pointmass rho==N", close(collapse_factor(p), 4.0))

    # 3. Two-point 50/50 -> H=1 bit, A_eff=2, A_inf=2
    p = [0.5, 0.5]
    check("2pt H==1", close(shannon_entropy(p), 1.0))
    check("2pt A_eff==2", close(eff_set_shannon(p), 2.0))
    check("2pt A_inf==2", close(eff_set_guessing(p), 2.0))

    # 4. Core invariant on a skewed posterior: 1 <= A_inf <= A_eff <= N
    p = [0.7, 0.2, 0.1]
    m = metrics(p)
    check("skew A_inf>=1", m["eff_set_guessing"] >= 1.0 - 1e-12)
    check("skew A_inf<=A_eff", m["eff_set_guessing"] <= m["eff_set_shannon"] + 1e-12)
    check("skew A_eff<=N", m["eff_set_shannon"] <= m["n_nominal"] + 1e-12)
    check("skew beta>=1/N", m["beta"] >= 1.0 / m["n_nominal"] - 1e-12)

    # 5. OSPEAD anchor ARITHMETIC: a posterior whose top mass is 0.235 -> A_inf ~ 4.255.
    #    (This checks the metric maps the OSPEAD number correctly; Part 2 supplies the real posterior.)
    others = [(1.0 - 0.235) / 15] * 15
    p = [0.235] + others
    check("ospead-arith beta==0.235", close(beta(p), 0.235))
    check("ospead-arith A_inf~=4.255", close(eff_set_guessing(p), 1.0 / 0.235))

    # 6. build_posterior, uniform inputs -> uniform posterior
    ages = [5, 50, 500, 5000]
    p = build_posterior(ages, pi_age=lambda a: 1.0)  # q=1, eps=1
    check("build uniform", all(close(x, 0.25) for x in p))

    # 7. build_posterior eligibility collapse (upgrade-ORACLE adversary):
    #    N=100 outputs, only k=5 held by upgraded wallets -> posterior uniform over 5.
    N, k = 100, 5
    ages = list(range(1, N + 1))
    p = build_posterior(ages, pi_age=lambda a: 1.0,
                        eligibility=lambda i: 1.0 if i < k else 0.0)
    m = metrics(p)
    check("oracle A_inf==k", close(m["eff_set_guessing"], k))
    check("oracle A_eff==k", close(m["eff_set_shannon"], k))
    check("oracle rho==N/k", close(m["collapse_factor"], N / k))

    # 8. Ring likelihood-ratio (f_spend/f_decoy): the member where f_spend beats
    #    f_decoy most must carry the most posterior mass.
    ages = [2, 20, 2000]
    f_spend = lambda a: math.exp(-a / 50.0)   # favours young
    f_decoy = lambda a: 1.0                    # flat sampler
    p = build_posterior(ages, pi_age=f_spend, sampling_density=f_decoy)
    check("ring-LR youngest is argmax", p[0] == max(p))
    check("ring-LR monotone", p[0] > p[1] > p[2])

    return passed


def _demo():
    """Illustrative numbers for the two migration adversaries over a toy whole-chain set."""
    N = 1_000_000
    ages = list(range(N))  # placeholder ages; flat prior here, so set size is what matters
    flat = lambda a: 1.0
    # realistic adversary: everyone equally plausible -> effective = nominal
    p_real = build_posterior(ages, pi_age=flat)
    # upgrade-oracle, 0.5% adopted early in ramp -> plausible set = the 5,000 upgraded outputs
    adopted = int(N * 0.005)
    p_oracle = build_posterior(ages, pi_age=flat,
                               eligibility=lambda i: 1.0 if i < adopted else 0.0)
    print("Toy whole-chain set, N = {:,}".format(N))
    print("  realistic adversary : A_inf = {:,.0f}  rho = {:.1f}".format(
        eff_set_guessing(p_real), collapse_factor(p_real)))
    print("  upgrade-oracle (0.5% adopted): A_inf = {:,.0f}  rho = {:,.0f}".format(
        eff_set_guessing(p_oracle), collapse_factor(p_oracle)))
    print("  -> the gap between these two bounds is the reportable finding.")


if __name__ == "__main__":
    n = _tests()
    print("all {} analytic assertions PASSED".format(n))
    print("-" * 56)
    _demo()
