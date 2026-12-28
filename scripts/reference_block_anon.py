#!/usr/bin/env python3
"""
reference_block_anon.py -- Quantify the anonymity-set (N_t) cost of FCMP++
reference_block staleness.

The reference wallet sets reference_block = tree_cache.n_synced_blocks() - 1
(src/wallet/tx_builder.cpp:1136): its locally tree-synced tip, no reorg lag. A wallet
that is `lag` blocks behind tip anchors to an older, SMALLER curve tree. The nominal
anonymity set N_t of an FCMP++ spend is the number of outputs in the tree at the
anchor. This script computes N_t(tip - lag) and the % lost vs anchoring at tip,
using the node's cumulative output-count-by-height.

Caveat: mainnet (ring-era) output distribution as a growth-rate stand-in; the FCMP
chain will differ, but the method and the shape of the cost curve carry over.
Stdlib only.
"""
import argparse, json, sys, time, urllib.request

SPENDABLE_AGE = 10  # outputs enter the tree ~after unlock; a small constant offset
LAGS = [0, 1, 2, 5, 10, 20, 50, 100, 500, 1000, 5000, 20000, 100000]


def post(url, payload, timeout=120, retries=5):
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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rpc", required=True)
    ap.add_argument("--window", type=int, default=100000, help="recent heights to fetch")
    args = ap.parse_args()

    tip = post(args.rpc + "/json_rpc", {"jsonrpc": "2.0", "id": "0", "method": "get_info"})["result"]["height"] - 1
    frm = max(1, tip - args.window)
    res = post(args.rpc + "/json_rpc",
        {"jsonrpc": "2.0", "id": "0", "method": "get_output_distribution",
         "params": {"amounts": [0], "from_height": frm, "to_height": tip,
                    "cumulative": True, "binary": False}})
    dist = res["result"]["distributions"][0]["distribution"]   # cumulative outputs, index 0 == height frm
    # N_t at an anchor height H (H in [frm, tip]) ~ cumulative outputs through H-SPENDABLE_AGE (tree holds unlocked outs)
    def cum_at(h):
        idx = h - frm
        if idx < 0: return None
        if idx >= len(dist): idx = len(dist) - 1
        return dist[idx]

    def N_t(anchor_h):
        return cum_at(anchor_h - SPENDABLE_AGE)

    nt_tip = N_t(tip)
    # recent growth rate: outputs per block over last 1000 and last 10000
    def rate(span):
        a = cum_at(tip - SPENDABLE_AGE); b = cum_at(tip - SPENDABLE_AGE - span)
        return (a - b) / span if (a is not None and b is not None) else float("nan")

    print(f"# tip={tip}  window=[{frm},{tip}]  N_t(tip)={nt_tip:,} outputs")
    print(f"# recent output growth: {rate(1000):.1f}/blk (1k window), {rate(10000):.1f}/blk (10k window)")
    print(f"\n{'lag(blk)':>9}{'~time':>12}{'N_t(anchor)':>16}{'outputs lost':>16}{'% anon lost':>13}")
    for lag in LAGS:
        if lag > args.window - SPENDABLE_AGE: continue
        nt = N_t(tip - lag)
        if nt is None: continue
        lost = nt_tip - nt
        pct = 100.0 * lost / nt_tip if nt_tip else 0.0
        # ~time at 120s/blk
        secs = lag * 120
        if secs < 3600: t = f"{secs//60}m"
        elif secs < 86400: t = f"{secs/3600:.1f}h"
        else: t = f"{secs/86400:.1f}d"
        print(f"{lag:>9}{t:>12}{nt:>16,}{lost:>16,}{pct:>12.4f}%")

    print("\n# Read: anchoring `lag` blocks behind tip costs `outputs lost` from the\n"
          "# nominal anonymity set. Even a large lag is a tiny FRACTION (the tree is huge),\n"
          "# but it is an ABSOLUTE loss of candidate outputs + a visible staleness signal.")


if __name__ == "__main__":
    main()
