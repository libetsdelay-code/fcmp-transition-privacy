#!/usr/bin/env python3
"""Fast ring-member age extractor: resolves creation heights from the local
cumulative RCT output-offset cache (bisect) instead of per-output get_outs RPC.
"""
import argparse, bisect, csv, json, os, sys, time, urllib.request
from array import array


def _post(url, payload, timeout=60, retries=5):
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
    raise RuntimeError(f"RPC call failed after {retries} tries: {last}")


class Node:
    def __init__(self, base):
        self.base = base.rstrip("/")
    def jsonrpc(self, method, params=None):
        res = _post(self.base + "/json_rpc",
                    {"jsonrpc": "2.0", "id": "0", "method": method, "params": params or {}})
        if res.get("error"):
            raise RuntimeError(f"{method} error: {res['error']}")
        return res["result"]
    def other(self, path, payload):
        return _post(self.base + "/" + path.lstrip("/"), payload)


def get_tip(node):
    return node.jsonrpc("get_info")["height"] - 1


def fetch_txs_json(node, tx_hashes):
    out = []
    for i in range(0, len(tx_hashes), 50):
        chunk = tx_hashes[i:i+50]
        res = node.other("get_transactions", {"txs_hashes": chunk, "decode_as_json": True})
        if res.get("txs"):
            for t in res["txs"]:
                raw = t.get("as_json")
                if raw: out.append(json.loads(raw))
        elif res.get("txs_as_json"):
            for raw in res["txs_as_json"]:
                out.append(json.loads(raw))
    return out


def ring_inputs_from_tx(tx):
    for vin in tx.get("vin", []):
        key = vin.get("key")
        if not key: continue
        if key.get("amount", 0) != 0: continue
        offs = key.get("key_offsets", [])
        if len(offs) < 2: continue
        absidx, running = [], 0
        for j, o in enumerate(offs):
            running = o if j == 0 else running + o
            absidx.append(running)
        yield absidx


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rpc", default="http://127.0.0.1:18081")
    ap.add_argument("--start-height", type=int, required=True)
    ap.add_argument("--target-inputs", type=int, default=100000)
    ap.add_argument("--max-blocks", type=int, default=100000)
    ap.add_argument("--min-ring", type=int, default=16)
    ap.add_argument("--out", required=True)
    ap.add_argument("--rct-cache", default="/root/rct_offsets_cache.bin")
    args = ap.parse_args()

    with open(args.rct_cache, "rb") as fh:
        rct = array("Q")
        rct.fromfile(fh, os.path.getsize(args.rct_cache) // 8)
    node = Node(args.rpc)
    tip = get_tip(node)
    h = min(args.start_height, tip)
    print(f"# tip {tip}; start {h}; rct len {len(rct)}", file=sys.stderr, flush=True)

    n_inputs = 0
    blocks_scanned = 0
    t0 = time.time()
    writer_f = open(args.out, "w", newline="")
    writer = csv.writer(writer_f)
    writer.writerow(["spend_height", "ring_size", "member_ages_blocks"])
    while n_inputs < args.target_inputs and blocks_scanned < args.max_blocks and h > 0:
        try:
            blk = node.jsonrpc("get_block", {"height": h})
            tx_hashes = blk.get("tx_hashes", []) or []
            if tx_hashes:
                txs = fetch_txs_json(node, tx_hashes)
                rings = []
                for tx in txs:
                    for absidx in ring_inputs_from_tx(tx):
                        if len(absidx) < args.min_ring:
                            continue
                        rings.append(absidx)
                for absidx in rings:
                    ages = [h - bisect.bisect_right(rct, g) for g in absidx]
                    if any(a < 0 for a in ages):
                        continue
                    writer.writerow([h, len(ages), " ".join(str(a) for a in ages)])
                    n_inputs += 1
        except Exception as e:
            print(f"  ! block {h}: {e}", file=sys.stderr, flush=True)
        h -= 1
        blocks_scanned += 1
        if blocks_scanned % 200 == 0:
            print(f"  .. scanned {blocks_scanned} blocks, {n_inputs} inputs, {time.time()-t0:.0f}s",
                  file=sys.stderr, flush=True)
    writer_f.close()
    print(f"# DONE inputs {n_inputs} blocks {blocks_scanned} elapsed {time.time()-t0:.1f}s out {args.out}",
          file=sys.stderr, flush=True)


if __name__ == "__main__":
    main()
