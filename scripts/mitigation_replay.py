#!/usr/bin/env python3
"""Replay reference_block anchor policies on a collected G dataset.

Policies:
  status_quo          actual reference_block
  reanchor_broadcast  R' = T - 1 (fresh tip at broadcast/mine block)
  jitter_W            R' = T - 1 - U{0..W-1}, independent per tx (W blocks)
  cap_reuse_K         original shared-R clusters split into chunks of <=K txs,
                      each chunk given a distinct anchor (builder refresh every K txs)

Metrics are cluster-based: a shared anchor links txs; cross-block clusters
(span >= 1) and long-span clusters (span >= 10) are the batch-reuse signal.
Same-block tip bursts (R'=T-1, span=0) are public-tip clusters, not stale batches.
"""
import csv, gzip, json, random, statistics, sys
from collections import Counter, defaultdict

DEFAULT_PATH = 'results/g_dist_large.csv.gz'
TOP_R = [3105584, 3106033, 3106267]
JITTER_W = [2, 5, 10, 20, 50]
CAP_K = [100, 250, 500, 1000]
TRIALS = 20


def load(path):
    fh = gzip.open(path, 'rt', newline='') if path.endswith('.gz') else open(path, newline='')
    rows = list(csv.DictReader(fh))
    for r in rows:
        for k in ('T', 'R', 'G', 'nin', 'nout'):
            r[k] = int(r[k])
    return rows


def stats_for(rows, anchors):
    by = defaultdict(list)
    for i, a in enumerate(anchors):
        by[a].append(i)
    clusters = []
    for a, idxs in by.items():
        Ts = [rows[i]['T'] for i in idxs]
        clusters.append((len(idxs), max(Ts) - min(Ts)))
    n_ge10 = sum(n for n, span in clusters if n >= 10)
    n_cross_ge10 = sum(n for n, span in clusters if n >= 10 and span >= 1)
    n_long_ge10 = sum(n for n, span in clusters if n >= 10 and span >= 10)
    return {
        'n_anchors': len(by),
        'largest_cluster': max(n for n, span in clusters),
        'largest_span': max(span for n, span in clusters),
        'largest_crossblock_cluster': max([n for n, span in clusters if span >= 1], default=0),
        'largest_longspan_cluster': max([n for n, span in clusters if span >= 10], default=0),
        'frac_cluster_ge10': n_ge10 / len(rows),
        'frac_crossblock_ge10': n_cross_ge10 / len(rows),
        'frac_longspan_ge10': n_long_ge10 / len(rows),
    }


def fragment_for(rows, anchors, topR):
    idxs = [i for i, r in enumerate(rows) if r['R'] == topR]
    counts = Counter(anchors[i] for i in idxs)
    return {
        'n': len(idxs),
        'n_anchors': len(counts),
        'largest_fragment': max(counts.values()),
        'largest_fragment_frac': max(counts.values()) / len(idxs),
    }


def cap_anchors(rows, K):
    by = defaultdict(list)
    for i, r in enumerate(rows):
        by[r['R']].append(i)
    anchors = [None] * len(rows)
    for R, idxs in by.items():
        idxs.sort(key=lambda i: (rows[i]['T'], rows[i].get('tx_hash', '')))
        for chunk_no, start in enumerate(range(0, len(idxs), K)):
            a = R if chunk_no == 0 else (R, chunk_no)
            for i in idxs[start:start + K]:
                anchors[i] = a
    return anchors


def summarize(rows, anchors, policy, param, trials=1, trial_stats=None):
    st = stats_for(rows, anchors)
    out = {'policy': policy, 'param': param, 'trials': trials}
    out.update(st)
    for topR in TOP_R:
        fr = fragment_for(rows, anchors, topR)
        out[f'R{topR}_anchors'] = fr['n_anchors']
        out[f'R{topR}_largest_fragment'] = fr['largest_fragment']
        out[f'R{topR}_largest_fragment_frac'] = round(fr['largest_fragment_frac'], 6)
    if trial_stats:
        # add jitter trial spread for the headline metrics
        for key in ('largest_cluster', 'largest_crossblock_cluster', 'frac_crossblock_ge10'):
            vals = [t[key] for t in trial_stats]
            out[f'{key}_mean'] = round(statistics.mean(vals), 6)
            out[f'{key}_max'] = max(vals)
    return out


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_PATH
    out_csv = sys.argv[2] if len(sys.argv) > 2 else 'results/mitigation_replay.csv'
    out_trials = sys.argv[3] if len(sys.argv) > 3 else 'results/mitigation_replay_jitter_trials.csv'
    out_json = sys.argv[4] if len(sys.argv) > 4 else 'results/mitigation_replay_summary.json'
    rows = load(path)
    print('loaded', len(rows), 'txs', flush=True)

    summary_rows = []
    jitter_trial_rows = []

    # status quo
    summary_rows.append(summarize(rows, [r['R'] for r in rows], 'status_quo', 'actual'))

    # re-anchor at broadcast
    summary_rows.append(summarize(rows, [r['T'] - 1 for r in rows], 'reanchor_broadcast', 'T-1'))

    # jittered anchor
    for W in JITTER_W:
        trial_stats = []
        for seed in range(TRIALS):
            rng = random.Random(1000 + seed)
            anchors = [r['T'] - 1 - rng.randrange(W) for r in rows]
            st = stats_for(rows, anchors)
            trial_stats.append(st)
            row = {'policy': f'jitter_{W}', 'W': W, 'trial': seed}
            row.update(st)
            for topR in TOP_R:
                fr = fragment_for(rows, anchors, topR)
                row[f'R{topR}_anchors'] = fr['n_anchors']
                row[f'R{topR}_largest_fragment'] = fr['largest_fragment']
                row[f'R{topR}_largest_fragment_frac'] = round(fr['largest_fragment_frac'], 6)
            jitter_trial_rows.append(row)
        # aggregate mean anchors for top clusters too
        mean_anchors = {}
        mean_frag = {}
        for topR in TOP_R:
            mean_anchors[topR] = round(statistics.mean(t[f'R{topR}_anchors'] for t in
                                      [dict(r) for r in jitter_trial_rows if r['W'] == W]), 2)
            mean_frag[topR] = round(statistics.mean(t[f'R{topR}_largest_fragment'] for t in
                                     [dict(r) for r in jitter_trial_rows if r['W'] == W]), 2)
        # build a representative summarize row from mean stats
        agg = {k: statistics.mean(t[k] for t in trial_stats) for k in trial_stats[0]}
        out = {'policy': f'jitter_{W}', 'param': f'W={W}', 'trials': TRIALS}
        out.update({k: round(v, 6) if isinstance(v, float) else v for k, v in agg.items()})
        for topR in TOP_R:
            out[f'R{topR}_anchors'] = mean_anchors[topR]
            out[f'R{topR}_largest_fragment'] = mean_frag[topR]
        for key in ('largest_cluster', 'largest_crossblock_cluster', 'frac_crossblock_ge10'):
            vals = [t[key] for t in trial_stats]
            out[f'{key}_mean'] = round(statistics.mean(vals), 6)
            out[f'{key}_max'] = max(vals)
        summary_rows.append(out)

    # cap batch reuse
    for K in CAP_K:
        anchors = cap_anchors(rows, K)
        summary_rows.append(summarize(rows, anchors, f'cap_reuse_{K}', f'K={K}'))

    # write outputs
    fieldnames = list(summary_rows[0].keys())
    for row in summary_rows:
        for k in row:
            if k not in fieldnames:
                fieldnames.append(k)
    with open(out_csv, 'w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=fieldnames, extrasaction='ignore')
        w.writeheader()
        w.writerows(summary_rows)
    if jitter_trial_rows:
        tf = list(jitter_trial_rows[0].keys())
        with open(out_trials, 'w', newline='') as fh:
            w = csv.DictWriter(fh, fieldnames=tf, extrasaction='ignore')
            w.writeheader()
            w.writerows(jitter_trial_rows)
    with open(out_json, 'w') as fh:
        json.dump(summary_rows, fh, indent=2)
    print('wrote', out_csv, out_trials, out_json, flush=True)

    # print compact table
    for r in summary_rows:
        print(f"{r['policy']:20s} anchors={r['n_anchors']:5} largest={r['largest_cluster']:5} "
              f"largest_x={r['largest_crossblock_cluster']:5} "
              f"frac_x>=10={r['frac_crossblock_ge10']:.4f} "
              f"frac_long>=10={r['frac_longspan_ge10']:.4f} "
              f"top1_anchors={r['R3105584_anchors']} top1_frag={r['R3105584_largest_fragment']}")


if __name__ == '__main__':
    main()
