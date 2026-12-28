#!/usr/bin/env python3
"""wallet_refresh_sim.py -- simulate FCMP++ reference_block sharing under wallet
refresh intervals.

Code facts (seraphis-migration/monero v0.19.0.0-beta.3.1):
  * wallet-rpc default auto-refresh: DEFAULT_AUTO_REFRESH_PERIOD = 20 s
    (src/wallet/wallet_rpc_server.cpp:66)
  * wallet-cli refresh period: REFRESH_PERIOD = 90 s
    (src/simplewallet/simplewallet.cpp:127)
  * tx_builder anchors to the cached tree tip:
        reference_block = tree_cache.n_synced_blocks() - 1
    (src/wallet/tx_builder.cpp:1133-1136)
  * tree cache advances only on refresh; transfer/transfer_split do not refresh
    synchronously (wallet_rpc_server.cpp on_transfer/on_transfer_split;
    simplewallet.cpp transfer_main).

Model:
  * Block time: deterministic 120 s or Poisson (exp mean 120 s), as selected.
  * Refresh every P seconds (P=20 RPC, P=90 CLI), at phase offset phi.
  * At a refresh at time r, the wallet's synced tip is H(r) (current block height).
    A tx built at t uses R = H(last_refresh) - 1; current tip T = H(t);
    G = T - R = H(t) - H(last_refresh) + 1 (before mempool dwell).
  * Two txs from the same wallet built between the same two refreshes share R.

Stdlib only.
"""
import argparse
import math
import random
import statistics


def simulate_chain(mode, t_end, rng, block_time=120.0):
    """Return sorted block heights boundary times: times[k] = time block k is mined."""
    times = [0.0]
    t = 0.0
    if mode == "deterministic":
        while t < t_end:
            t += block_time
            times.append(t)
    else:  # poisson
        while t < t_end:
            t += rng.expovariate(1.0 / block_time)
            times.append(t)
    return times


def height_at(times, t):
    """Number of blocks mined at or before t (0-based height of latest block)."""
    # binary search for rightmost times[i] <= t
    lo, hi = 0, len(times) - 1
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if times[mid] <= t:
            lo = mid
        else:
            hi = mid - 1
    return lo


def ref_at(t, period, phase, times):
    """reference_block for a tx built at time t under periodic refresh."""
    if t < phase:
        last_r = 0.0
    else:
        last_r = phase + math.floor((t - phase) / period) * period
    return height_at(times, last_r) - 1, height_at(times, t)


def run_single(period, mode, n=200000, seed=1, block_time=120.0):
    rng = random.Random(seed)
    t_end = n * block_time / 10.0
    times = simulate_chain(mode, t_end, rng, block_time)
    g_counts = {}
    for _ in range(n):
        t = rng.uniform(0, times[-1] - 1)
        phase = rng.uniform(0, period)
        r, tip = ref_at(t, period, phase, times)
        g = tip - r
        g_counts[g] = g_counts.get(g, 0) + 1
    total = sum(g_counts.values())
    return {k: v / total for k, v in sorted(g_counts.items())}


def run_schedule(period, times, start_t, deltas, phase=0.0):
    """Given tx build times start_t + cumulative deltas, return cluster sizes
    of txs sharing reference_block."""
    refs = []
    for d in deltas:
        t = start_t + d
        r, _ = ref_at(t, period, phase, times)
        refs.append(r)
    # clusters by equal R
    counts = {}
    for r in refs:
        counts[r] = counts.get(r, 0) + 1
    return refs, sorted(counts.values(), reverse=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["deterministic", "poisson"], default="poisson")
    ap.add_argument("--n", type=int, default=200000)
    args = ap.parse_args()
    print(f"# Wallet refresh / reference_block simulation ({args.mode} chain, 120s mean block time)\n")
    for name, p in [("wallet-rpc (20 s)", 20.0), ("wallet-cli (90 s)", 90.0)]:
        dist = run_single(p, args.mode, n=args.n, seed=42)
        print(f"## {name} — single random transaction")
        for g, frac in dist.items():
            print(f"- G={g}: {frac*100:.2f}%")
        print()

    # Sequential / batch schedules (use a deterministic chain for reproducibility)
    rng = random.Random(7)
    times = simulate_chain("deterministic", 200000.0, rng)
    schedules = {
        "2 txs 5 s apart": [0, 5],
        "5 txs 5 s apart": [0, 5, 10, 15, 20],
        "5 txs 30 s apart": [0, 30, 60, 90, 120],
        "5 txs 120 s apart": [0, 120, 240, 360, 480],
        "batch 100 txs back-to-back": [0] * 100,
        "offline batch 10 txs same snapshot": [0] * 10,
    }
    print("## Same-wallet tx clusters (deterministic 120 s blocks)\n")
    print("| schedule | wallet-rpc 20 s max cluster | wallet-cli 90 s max cluster |")
    print("|---|---:|---:|")
    for label, deltas in schedules.items():
        _, c20 = run_schedule(20.0, times, 1000.0, deltas)
        _, c90 = run_schedule(90.0, times, 1000.0, deltas)
        print(f"| {label} | {max(c20)} | {max(c90)} |")
    print()

    # Ordinary low-rate user: probability two consecutive sends fall in one window.
    print("## Probability two random sends fall inside one refresh window (Poisson sends)\n")
    print("Assuming inter-send time exponential with given mean; probability a random")
    print("gap < P is 1 - exp(-P/mean).\n")
    print("| sends/day | mean gap | P=20 s | P=90 s |")
    print("|---:|---:|---:|---:|")
    for spd in [0.1, 1, 10, 100]:
        mean_gap = 86400.0 / spd
        p20 = 1 - math.exp(-20.0 / mean_gap)
        p90 = 1 - math.exp(-90.0 / mean_gap)
        print(f"| {spd} | {mean_gap:.0f} s | {p20*100:.4f}% | {p90*100:.4f}% |")
    print()
    print("Note: batch builders, exchange withdrawals and offline signers build multiple")
    print("txs in one window by construction, so they share R regardless of refresh rate.")


if __name__ == "__main__":
    main()
