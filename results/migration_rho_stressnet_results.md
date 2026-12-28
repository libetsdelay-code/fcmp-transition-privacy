# migration_rho.py — stressnet result (2026-12-28)

Node: seraphis-migration/monero v0.19.0.0-beta.3.1, stressnet (--testnet),
synced at height 3,156,606. Distribution fetched from height 1,220,516 to tip.
N_t = 9,489,138 outputs across 1,936,081 ages (youngest 10 blocks, oldest
1,936,090 blocks). Prior: wallet2 log-time gamma (shape 19.28, rate 1.61).

| adoption a | N_t | A_inf realistic | rho realistic | A_inf oracle | rho oracle | n_eligible |
|---:|---:|---:|---:|---:|---:|---:|
| 0.001 | 9489138 | 1182.3 | 8025.79 | 289.4 | 32792.01 | 9490 |
| 0.002 | 9489138 | 1182.3 | 8025.79 | 312.9 | 30329.90 | 18979 |
| 0.005 | 9489138 | 1182.3 | 8025.79 | 342.2 | 27726.84 | 47447 |
| 0.010 | 9489138 | 1182.3 | 8025.79 | 368.5 | 25751.06 | 94948 |
| 0.020 | 9489138 | 1182.3 | 8025.79 | 413.7 | 22939.52 | 189792 |
| 0.050 | 9489138 | 1182.3 | 8025.79 | 534.9 | 17739.72 | 474516 |
| 0.100 | 9489138 | 1182.3 | 8025.79 | 717.3 | 13229.44 | 951280 |
| 0.200 | 9489138 | 1182.3 | 8025.79 | 1070.3 | 8866.13 | 1897880 |
| 0.500 | 9489138 | 1182.3 | 8025.79 | 1169.0 | 8117.30 | 4745201 |
| 1.000 | 9489138 | 1182.3 | 8025.79 | 1182.3 | 8025.79 | 9489138 |

Reproduce (against a synced stressnet node):

```bash
python3 scripts/migration_rho.py --rpc http://127.0.0.1:28081 \
  --from-height 1220516 --prior gamma --out results/rho_stressnet_gamma.csv
```
