# FCMP++ transaction measurements — v2 (beta stressnet, same-node)

**Date:** 2026-12-14
**Node:** built from source `seraphis-migration/monero` tag `v0.19.0.0-beta.3.1`
(commit `d80596ad18110390b6ca97a77e29aba36f4644c9`, integrity-verified against the pinned hash),
run on `--testnet` (the FCMP++ & Carrot beta stressnet), fully synced to tip (~3,152,8xx).
Single host, 12-core CPU VM. **All comparisons below are from this one node → same hardware.**

> Beta stressnet, not mainnet; proof formats may still change before mainnet. Every number
> here is reproducible from the node + a throwaway wallet. Caveats are stated, not buried.

## TL;DR

FCMP++ trades ~1-of-16 ring anonymity for **full-chain** membership (every output on the chain
is a plausible spend). The measured cost of that trade, same 2-in/2-out shape:

| Metric | Today (CLSAG + BP+) | FCMP++ | Ratio |
|---|---|---|---|
| Tx size, 2-in/2-out | 2,202 B | **8,765 B** | **~4.0×** |
| Verification, 2-in/2-out | (sub-ms, well documented) | **~49 ms** | much heavier |
| Wallet scan / tx | ECDH per output | **~0.059 ms/tx** | ~unchanged (cheap) |

**Scanning stays cheap; size and verification are where the cost is.**

## 1. Transaction size

Decoded real txs off-chain (`get_transactions`, `decode_as_json`); size = serialized blob bytes.

Baseline is a **real pre-fork CLSAG+BP+ tx on the same chain** (height 3,101,930, rct type 6) —
not a literature figure.

| Tx | Shape | rct type | Bytes |
|----|-------|----------|-------|
| CLSAG + BP+ (today) | 2-in / 2-out | 6 | **2,202** |
| FCMP++ | 1-in / 2-out | 7 | 6,618 |
| FCMP++ | 2-in / 2-out | 7 | **8,765** |
| FCMP++ | 4-in / 2-out | 7 | 11,011 |
| FCMP++ | 8-in / 2-out | 7 | 15,375 |
| FCMP++ | 2-in / 4-out | 7 | 9,113 |
| FCMP++ | 2-in / 8-out | 7 | 9,677 |
| FCMP++ | 2-in / 16-out | 7 | 10,741 |

- **FCMP++ 2/2 vs CLSAG 2/2: 8,765 vs 2,202 B ≈ 4.0×** (+6,563 B, +298%).
- **~+1,250 bytes per input** (the full-chain membership proof — the expensive axis; vs ~500–600 B/input for a CLSAG ring-16 input).
- **~+135 bytes per output** (commitment + BP+ range-proof growth — cheap).

## 2. Transaction structure

2-in/2-out FCMP++ tx: `version 2`, `rct_signatures.type = 7`, prunable components:
```
nbp, bpp, reference_block, n_tree_layers, fcmp_pp, pseudoOuts
```
- `fcmp_pp` — the full-chain membership proof.
- `reference_block` + `n_tree_layers` — anchors the proof to the curve-tree root at that block/depth.
- `bpp` — BulletproofPlus range proofs (role unchanged from today).
- `pseudoOuts` — amount commitments (unchanged).

Type 7 is new (today's mainnet is type 6; CLSAG is type 5). Fee for the 2/2 tx was 681,975 atomic
(~6.8e-7 XMR) at priority 0 — tiny, but these are stressnet fee params, not mainnet-representative.

## 3. Verification time (cold, isolated)

Timed `send_raw_transaction (do_not_relay)` per tx. **Each tx has a distinct hash and the pool was
flushed before each submit, so every measurement is a full cold verify — not a cache hit.** (A naive
repeat-submit of the *same* tx returns ~9.7 ms flat; that is the verified-tx cache and is NOT a real
verify — an easy trap, flagged here so nobody quotes it.)

| Shape | Verify (ms) |
|---|---|
| 1-in / 2-out | ~35 |
| 2-in / 2-out | ~49 |
| 4-in / 2-out | ~63–68 |
| 8-in / 2-out | ~84–101 |

- **~49 ms to verify a standard 2-in/2-out FCMP++ tx** on this CPU.
- **~+9.5 ms per additional input** (membership-proof verification dominates; outputs add little).

**Aggregate corroboration:** during initial sync, crossing the FCMP++ fork (block 3,102,800) the
block rate collapsed from ~14,000 blocks/min (pre-fork) to ~35 blocks/min (~1.7 s/block across 5
cores) through the spam burst — the end-to-end verification cost under load.

## 4. Wallet scan cost

Measured with a **fresh view-only wallet** (view key only) restored below a target height; the initial
refresh genuinely climbs from `restore_height` to tip, so it is timeable. Isolated the dense region by
**differencing** two full scans (restore 3,102,800 vs 3,104,800 → tip):

- Dense window 3,102,800–3,104,799 = **568,088 txs**.
- Differenced scan time ≈ **33.2 s → ~0.059 ms/tx** (~17,000 txs/s), view-key output scan.
- Full post-fork scan (fork→tip, 50,058 blocks incl. the 485-tx/block burst): **~48.6 s**.

**Finding: FCMP++ does not make wallet scanning expensive** — it's still cheap ECDH per output.
Scanning the entire post-fork chain took ~49 s, versus *hours* to verify it during sync. The cost of
FCMP++ is in proof size and proof verification, not in scanning.

⚠️ *Method note:* a first attempt scanned a near-empty recent window (avg ~0 txs/block) and gave a
meaningless "14,800 blocks/s"; discarded. The number above is over the verified-dense window.
View-only wallet owns nothing, so this is the no-match ECDH cost, which dominates real scanning anyway.

## 5. Operational finding (sync on a thin peer set)

Node stuck ~30 min at pre-fork block 2,302,399: reachable stressnet seeds were **pruned** nodes
lacking the needed stripe (`next_needed_pruning_seed: 3`); monerod kept banning them for slow span
delivery until out of peers. **Fix: raised `out_peers` 12→64 live via `POST /out_peers`** → reached an
unpruned peer, gap cleared immediately. `out_peers` resets to 12 on restart. Useful for anyone syncing
the beta stressnet on a thin peer set.

## 6. Open / next

- Isolated **verification microbenchmark** calling the verify routine directly (the ~49 ms figure is
  via the RPC path with distinct-tx cold verifies — good, but a direct bench would remove RPC overhead).
- **Mainnet-representative fees** (stressnet fee params differ).
- Confirm the **per-input size slope** is ~constant to higher input counts (wallet rounded input
  selection to 1/2/4/8 here).

---
*Reproduce: node as above; `monero-wallet-rpc --testnet --daemon-address 127.0.0.1:28081 --wallet-dir
… --disable-rpc-login`; throwaway empty-password wallet; `transfer {do_not_relay:true, get_tx_hex:true}`
for builds; `send_raw_transaction {do_not_relay:true}` with a per-call `flush_txpool` for cold verifies;
fresh view-only wallet (`generate_from_keys` + `restore_height`) for scan timing.*
