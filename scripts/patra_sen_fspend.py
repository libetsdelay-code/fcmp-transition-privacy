#!/usr/bin/env python3
"""
patra_sen_fspend.py -- OSPEAD-style nonparametric real-spend estimator + MAP-decoder
calibration gate, ported to pure stdlib.

Independent port of Rucknium's OSPEAD method (github.com/Rucknium/OSPEAD,
CCS-milestone-2): estimate the real-spend age PMF f_S from observed ring-member
ages, using the decoy distribution as the known mixture component.

Method (faithful to OSPEAD's patra.sen.bjr + the uniform-transform trick):
  Each RingCT ring = 15 decoys + 1 real spend, so the observed member-age
  distribution is the two-component mixture
        F_obs(a) = (1-alpha)*G(a) + alpha*F_S(a),   alpha = 1/16,
  where G = decoy CDF (wallet2 gamma_picker, verified port below) is KNOWN.
  The naive estimator  F_S = (F_obs - (1-alpha)G)/alpha  is non-monotone and
  produces negative mass (the failure we already confirmed: ~41% MAP success).
  OSPEAD's fix = Patra-Sen: project the naive estimator onto the space of valid
  CDFs by *isotonic regression* (PAVA, increasing), weighted by the observed PMF.
  OSPEAD does PAVA in the probability-integral-transformed domain (where decoys
  are U[0,1]); because s=G(a) is monotone, PAVA directly on F_hat(a) in age-space
  with Fb=G(a) is the identical estimator and needs no inverse-transform step.

Then the MAP-decoder attack success (Aeeneh 2021 / eq-map-decoder-simple) is
computed analytically from f_S and the decoy PMF:
        L = sum_i f_S(i) * ( sum_{j: lr_j < lr_i} f_D(j) )^15 ,   lr = f_S/f_D.
OSPEAD's published value against the status-quo gamma decoy = 23.54% (eff ring 4.2).
Reproducing that number here validates the whole pipeline independently of
Rucknium's unpublished f_S artifact -- the calibration gate.

Stdlib only. Run against a local node RPC (for the decoy Monte-Carlo):
    python3 patra_sen_fspend.py --rings rings.csv \
        --decoy-samples 4000000 --out fspend_estimate.csv
"""

import argparse, bisect, csv, json, math, random, sys, time
from array import array
import urllib.request

# --- verified constants (wallet2.cpp / cryptonote_config.h) ---
GAMMA_SHAPE = 19.28
GAMMA_SCALE = 1.0 / 1.61
DIFFICULTY_TARGET_V2 = 120
SPENDABLE_AGE = 10
DEFAULT_UNLOCK_TIME = SPENDABLE_AGE * DIFFICULTY_TARGET_V2
RECENT_SPEND_WINDOW = 15 * DIFFICULTY_TARGET_V2
BLOCKS_IN_A_YEAR = 86400 * 365 // DIFFICULTY_TARGET_V2
RCT_ACTIVATION = 1220516
RING_SIZE = 16
N_DECOYS = RING_SIZE - 1            # exponent in the MAP-decoder success formula
ALPHA = 1.0 / RING_SIZE            # real-spend mixing proportion


def _post(url, payload, timeout=120, retries=5):
    data = json.dumps(payload).encode()
    last = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read().decode())
        except Exception as e:
            last = e
            time.sleep(1 + attempt)
    raise RuntimeError(f"RPC failed after {retries} tries: {last}")


def fetch_rct_offsets(rpc, tip, window=400000):
    offs = array("Q")
    start = RCT_ACTIVATION
    while start <= tip:
        to = min(start + window - 1, tip)
        res = _post(rpc + "/json_rpc",
            {"jsonrpc": "2.0", "id": "0", "method": "get_output_distribution",
             "params": {"amounts": [0], "from_height": start, "to_height": to,
                        "cumulative": True, "binary": False}})
        if "result" not in res:
            raise RuntimeError(f"get_output_distribution error: {res.get('error')}")
        offs.extend(res["result"]["distributions"][0]["distribution"])
        print(f"  .. rct blocks {start}..{to} ({len(offs)} so far)", file=sys.stderr)
        start = to + 1
    full = array("Q", [0]) * RCT_ACTIVATION
    full.extend(offs)
    return full


class GammaPicker:
    """Faithful port of wallet2.cpp gamma_picker (copied from decoy_compare.py)."""
    def __init__(self, rct_offsets):
        self.o = rct_offsets
        n = len(rct_offsets)
        blocks_to_consider = min(n, BLOCKS_IN_A_YEAR)
        if blocks_to_consider < n:
            outputs_to_consider = rct_offsets[-1] - rct_offsets[n - blocks_to_consider - 1]
        else:
            outputs_to_consider = rct_offsets[-1]
        self.end_idx = n - (max(1, SPENDABLE_AGE) - 1)
        self.num_rct_outputs = rct_offsets[self.end_idx - 1]
        if self.num_rct_outputs == 0 or outputs_to_consider == 0:
            raise ValueError("no rct outputs")
        self.average_output_time = DIFFICULTY_TARGET_V2 * blocks_to_consider / float(outputs_to_consider)

    def pick_block(self):
        x = math.exp(random.gammavariate(GAMMA_SHAPE, GAMMA_SCALE))
        if x > DEFAULT_UNLOCK_TIME:
            x -= DEFAULT_UNLOCK_TIME
        else:
            x = random.randrange(RECENT_SPEND_WINDOW)
        output_index = int(x / self.average_output_time)
        if output_index >= self.num_rct_outputs:
            return None
        output_index = self.num_rct_outputs - 1 - output_index
        idx = bisect.bisect_left(self.o, output_index, 0, self.end_idx)
        if idx >= self.end_idx:
            return None
        first_rct = self.o[idx - 1] if idx > 0 else 0
        if self.o[idx] - first_rct == 0:
            return None
        return idx


def pava_increasing2(y, w):
    """Weighted PAVA, non-decreasing. Returns fitted sequence of same length."""
    n = len(y)
    v = []      # block mean
    ww = []     # block weight
    cnt = []    # block size
    for i in range(n):
        v.append(y[i]); ww.append(w[i] if w[i] > 0 else 1e-12); cnt.append(1)
        while len(v) > 1 and v[-2] > v[-1]:
            v2 = v.pop(); w2 = ww.pop(); c2 = cnt.pop()
            v1 = v.pop(); w1 = ww.pop(); c1 = cnt.pop()
            v.append((v1 * w1 + v2 * w2) / (w1 + w2)); ww.append(w1 + w2); cnt.append(c1 + c2)
    out = []
    for m, c in zip(v, cnt):
        out.extend([m] * c)
    return out


def empirical_cdf_at(sorted_vals, grid):
    """CDF of sorted_vals evaluated at each age in grid (right-continuous)."""
    n = len(sorted_vals)
    return [bisect.bisect_right(sorted_vals, g) / n for g in grid]


def map_decoder_success(f_S, f_D):
    """Average MAP-decoder attack success: sum_i f_S_i (sum_{j: lr_j<lr_i} f_D_j)^N_DECOYS."""
    n = len(f_S)
    lr = [(f_S[i] / f_D[i] if f_D[i] > 0 else (float("inf") if f_S[i] > 0 else 0.0)) for i in range(n)]
    order = sorted(range(n), key=lambda i: lr[i])
    cum_below = [0.0] * n
    running = 0.0; k = 0
    while k < n:
        j = k
        while j < n and lr[order[j]] == lr[order[k]]:
            j += 1
        for t in range(k, j):
            cum_below[order[t]] = running
        for t in range(k, j):
            running += f_D[order[t]]
        k = j
    return sum(f_S[i] * (cum_below[i] ** N_DECOYS) for i in range(n))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rpc", default="http://127.0.0.1:18081")
    ap.add_argument("--rings", default="rings.csv")
    ap.add_argument("--decoy-samples", type=int, default=4_000_000)
    ap.add_argument("--grid", type=int, default=1500, help="log-spaced age support points")
    ap.add_argument("--out", default="fspend_estimate.csv")
    ap.add_argument("--seed", type=int, default=314)
    args = ap.parse_args()
    random.seed(args.seed)

    # 1. observed ring-member ages
    observed = []
    with open(args.rings) as f:
        rd = csv.reader(f); next(rd, None)
        for row in rd:
            if len(row) < 3:
                continue
            observed.extend(int(x) for x in row[2].split())
    observed.sort()
    print(f"# observed ring members: {len(observed)}  (min {observed[0]}, max {observed[-1]})", file=sys.stderr)

    # 2. decoy model via the verified gamma_picker Monte-Carlo
    tip = _post(args.rpc + "/json_rpc", {"jsonrpc": "2.0", "id": "0", "method": "get_info"})["result"]["height"] - 1
    print(f"# tip {tip}; fetching rct distribution ...", file=sys.stderr)
    rct = fetch_rct_offsets(args.rpc, tip)
    picker = GammaPicker(rct)
    ref_tip = len(rct) - 1
    decoy = []
    bad = 0; t0 = time.time()
    while len(decoy) < args.decoy_samples:
        b = picker.pick_block()
        if b is None:
            bad += 1; continue
        decoy.append(ref_tip - b)
    decoy.sort()
    print(f"# decoy samples: {len(decoy)} ({bad} rerolled) in {time.time()-t0:.0f}s; "
          f"avg_output_time={picker.average_output_time:.2f}s", file=sys.stderr)

    # 3. support grid (log-spaced ages), plus exact small ages near the 10-block lock
    amax = max(observed[-1], decoy[-1])
    lo = 1.0
    grid = sorted(set(
        list(range(SPENDABLE_AGE, 200)) +
        [int(round(lo * (amax / lo) ** (i / args.grid))) for i in range(args.grid + 1)]
    ))
    grid = [g for g in grid if g >= 1]

    G = empirical_cdf_at(decoy, grid)       # decoy CDF  (known mixture component)
    Fobs = empirical_cdf_at(observed, grid)  # observed member-age CDF

    # 4. Patra-Sen: naive estimator then isotonic (PAVA) projection to a valid CDF
    F_hat = [(Fobs[k] - (1 - ALPHA) * G[k]) / ALPHA for k in range(len(grid))]
    w = [max(Fobs[k] - (Fobs[k-1] if k > 0 else 0.0), 1e-12) for k in range(len(grid))]  # obs pmf weights
    Fs = pava_increasing2(F_hat, w)
    Fs = [min(1.0, max(0.0, x)) for x in Fs]
    # enforce monotone after clipping + renormalise endpoint to 1
    for k in range(1, len(Fs)):
        if Fs[k] < Fs[k-1]:
            Fs[k] = Fs[k-1]
    if Fs[-1] > 0:
        Fs = [x / Fs[-1] for x in Fs]

    # 5. PMFs over the grid cells and the MAP-decoder calibration number
    f_S = [max(Fs[k] - (Fs[k-1] if k > 0 else 0.0), 0.0) for k in range(len(grid))]
    f_D = [max(G[k] - (G[k-1] if k > 0 else 0.0), 0.0) for k in range(len(grid))]
    sS = sum(f_S) or 1.0; sD = sum(f_D) or 1.0
    f_S = [x / sS for x in f_S]; f_D = [x / sD for x in f_D]

    # naive (clip-negative) f_S for comparison
    fS_naive_raw = [max(16 * (Fobs[k]-(Fobs[k-1] if k>0 else 0.0)) - 15 * f_D[k], 0.0) for k in range(len(grid))]
    sN = sum(fS_naive_raw) or 1.0
    fS_naive = [x / sN for x in fS_naive_raw]

    succ = map_decoder_success(f_S, f_D)
    succ_naive = map_decoder_success(fS_naive, f_D)

    # 6. report
    def pct_of(cdf, p):
        for k in range(len(grid)):
            if cdf[k] >= p:
                return grid[k]
        return grid[-1]
    print("\n## OSPEAD-style real-spend estimate (Patra-Sen isotonic)  [grid points: %d]" % len(grid))
    print(f"{'quantile':>10}{'f_S(blocks)':>14}{'decoy(blocks)':>15}")
    Fdec = G
    for p in (0.10, 0.25, 0.50, 0.90, 0.99):
        print(f"  p{int(p*100):<7}{pct_of(Fs,p):>14}{pct_of(Fdec,p):>15}")
    print("\n## MAP-decoder calibration gate")
    print(f"  isotonic Patra-Sen  f_S : attack success = {100*succ:7.3f}%   eff ring = {1/succ if succ>0 else float('inf'):.2f}")
    print(f"  naive 16*obs-15*decoy   : attack success = {100*succ_naive:7.3f}%   eff ring = {1/succ_naive if succ_naive>0 else float('inf'):.2f}")
    print(f"  OSPEAD published target : attack success =  23.540%   eff ring = 4.20")

    with open(args.out, "w", newline="") as f:
        wtr = csv.writer(f)
        wtr.writerow(["age_blocks", "Fs_cdf", "fS_pmf", "decoy_cdf", "decoy_pmf"])
        for k in range(len(grid)):
            wtr.writerow([grid[k], f"{Fs[k]:.8f}", f"{f_S[k]:.3e}", f"{G[k]:.8f}", f"{f_D[k]:.3e}"])
    print(f"\n# wrote f_S estimate to {args.out}", file=sys.stderr)


if __name__ == "__main__":
    main()
