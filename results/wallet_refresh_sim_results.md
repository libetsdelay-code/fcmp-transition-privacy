# Wallet refresh / reference_block simulation (poisson chain, 120s mean block time)

## wallet-rpc (20 s) — single random transaction
- G=1: 92.06%
- G=2: 7.53%
- G=3: 0.39%
- G=4: 0.01%
- G=5: 0.00%

## wallet-cli (90 s) — single random transaction
- G=1: 70.31%
- G=2: 23.15%
- G=3: 5.43%
- G=4: 0.97%
- G=5: 0.13%
- G=6: 0.02%
- G=7: 0.00%
- G=8: 0.00%

## Same-wallet tx clusters (deterministic 120 s blocks)

| schedule | wallet-rpc 20 s max cluster | wallet-cli 90 s max cluster |
|---|---:|---:|
| 2 txs 5 s apart | 2 | 2 |
| 5 txs 5 s apart | 5 | 5 |
| 5 txs 30 s apart | 3 | 3 |
| 5 txs 120 s apart | 1 | 2 |
| batch 100 txs back-to-back | 100 | 100 |
| offline batch 10 txs same snapshot | 10 | 10 |

## Probability two random sends fall inside one refresh window (Poisson sends)

Assuming inter-send time exponential with given mean; probability a random
gap < P is 1 - exp(-P/mean).

| sends/day | mean gap | P=20 s | P=90 s |
|---:|---:|---:|---:|
| 0.1 | 864000 s | 0.0023% | 0.0104% |
| 1 | 86400 s | 0.0231% | 0.1041% |
| 10 | 8640 s | 0.2312% | 1.0363% |
| 100 | 864 s | 2.2882% | 9.8925% |

Note: batch builders, exchange withdrawals and offline signers build multiple
txs in one window by construction, so they share R regardless of refresh rate.
