import csv, json, math, statistics, bisect
from collections import defaultdict, Counter

G_PATH = '/home/persona/monero-research/g_dist_full.csv'
B_PATH = '/home/persona/monero-research/blocks_full.csv'
OUT_JSON = '/home/persona/fcmp-transition-privacy/results/mempool_fee_test.json'
OUT_CLUSTERS = '/home/persona/fcmp-transition-privacy/results/cluster_fee_stats.csv'

# --- blocks / intervals ---
blocks = {}
with open(B_PATH) as fh:
    rd = csv.DictReader(fh)
    for r in rd:
        blocks[int(r['height'])] = (int(r['timestamp']), int(r['num_txes']))
heights = sorted(blocks)
intervals = []
for h in heights[1:]:
    intervals.append(blocks[h][0] - blocks[h-1][0])
def pct(xs, p):
    xs = sorted(xs)
    return xs[int(round(p*(len(xs)-1)))]
int_med = statistics.median(intervals)
int_p90 = pct(intervals, 0.90)
int_p95 = pct(intervals, 0.95)
int_p99 = pct(intervals, 0.99)
ntx_vals = [blocks[h][1] for h in heights]
ntx_med = statistics.median(ntx_vals)
ntx_p90 = pct(ntx_vals, 0.90)
ntx_p95 = pct(ntx_vals, 0.95)
ntx_p99 = pct(ntx_vals, 0.99)
print('blocks', len(heights), 'interval median/p90/p95/p99', int_med, int_p90, int_p95, int_p99,
      'num_txes median/p90/p95/p99', ntx_med, ntx_p90, ntx_p95, ntx_p99, flush=True)

# --- rows ---
rows = []  # (T, R, G, ts, fee, nin, nout, extra, unlock)
with open(G_PATH) as fh:
    rd = csv.DictReader(fh)
    for r in rd:
        rows.append((int(r['T']), int(r['R']), int(r['G']), int(r['block_ts']),
                     int(r['fee']), int(r['nin']), int(r['nout']),
                     int(r['extra_len']), int(r['unlock_time'])))
N = len(rows)
print('rows', N, flush=True)

# block + block/shape fee lists
block_fees = defaultdict(list)
block_shape_fees = defaultdict(list)
for T, R, G, ts, fee, nin, nout, extra, unlock in rows:
    block_fees[T].append(fee)
    block_shape_fees[(T, nin, nout)].append(fee)
for k in block_fees:
    block_fees[k].sort()
for k in block_shape_fees:
    block_shape_fees[k].sort()

def fee_pct(T, nin, nout, fee):
    arr = block_shape_fees.get((T, nin, nout))
    if arr is None or len(arr) < 5:
        arr = block_fees[T]
    return bisect.bisect_right(arr, fee) / len(arr)

# per-tx fee percentile + fee per IO
tx_fee_pct = [0.0]*N
tx_fee_io = [0.0]*N
for i, (T, R, G, ts, fee, nin, nout, extra, unlock) in enumerate(rows):
    tx_fee_pct[i] = fee_pct(T, nin, nout, fee)
    tx_fee_io[i] = fee / max(1, nin + nout)

# G bins
g_bins = [(1, 1), (2, 2), (3, 13), (14, 10**9)]
print('\nG-bin fee stats:', flush=True)
gbin_out = []
for lo, hi in g_bins:
    idxs = [i for i, r in enumerate(rows) if lo <= r[2] <= hi]
    fees = [rows[i][4] for i in idxs]
    pcts = [tx_fee_pct[i] for i in idxs]
    fios = [tx_fee_io[i] for i in idxs]
    entry = {'bin': f'{lo}-{hi}' if hi < 10**9 else f'{lo}+', 'n': len(idxs),
             'fee_mean': round(statistics.mean(fees), 1), 'fee_median': statistics.median(fees),
             'fee_pct_mean': round(statistics.mean(pcts), 4),
             'fee_pct_median': round(statistics.median(pcts), 4),
             'fee_per_io_median': round(statistics.median(fios), 2)}
    gbin_out.append(entry)
    print(entry, flush=True)

# cluster stats
byR = defaultdict(list)
for i, r in enumerate(rows):
    byR[r[1]].append(i)

clusters = []
for R, idxs in byR.items():
    Ts = [rows[i][0] for i in idxs]
    Gs = [rows[i][2] for i in idxs]
    minT, maxT = min(Ts), max(Ts)
    span = maxT - minT
    nblocks = len(set(Ts))
    shapes = Counter((rows[i][5], rows[i][6]) for i in idxs)
    extras = Counter(rows[i][7] for i in idxs)
    top_shape, top_shape_n = shapes.most_common(1)[0]
    top_extra, top_extra_n = extras.most_common(1)[0]
    shape_frac = top_shape_n / len(idxs)
    extra_frac = top_extra_n / len(idxs)
    early = [i for i in idxs if rows[i][0] == minT]
    later = [i for i in idxs if rows[i][0] > minT]
    fp_early = statistics.mean(tx_fee_pct[i] for i in early) if early else None
    fp_later = statistics.mean(tx_fee_pct[i] for i in later) if later else None
    delta_fp = (fp_later - fp_early) if (fp_early is not None and fp_later is not None) else None
    # block congestion over span (heights minT+1..maxT)
    span_ints = []
    span_ntx = []
    if span > 0:
        for h in range(minT + 1, maxT + 1):
            if h in blocks and h - 1 in blocks:
                span_ints.append(blocks[h][0] - blocks[h-1][0])
            if h in blocks:
                span_ntx.append(blocks[h][1])
    mean_interval = statistics.mean(span_ints) if span_ints else None
    max_interval = max(span_ints) if span_ints else None
    frac_slow95 = (sum(1 for x in span_ints if x >= int_p95) / len(span_ints)) if span_ints else None
    mean_ntx = statistics.mean(span_ntx) if span_ntx else None
    frac_full95 = (sum(1 for x in span_ntx if x >= ntx_p95) / len(span_ntx)) if span_ntx else None
    fee_unique = len(set(rows[i][4] for i in idxs))
    top_fee_frac = Counter(rows[i][4] for i in idxs).most_common(1)[0][1] / len(idxs)
    clusters.append({
        'R': R, 'n': len(idxs), 'nblocks': nblocks, 'span': span,
        'minG': minT - R, 'maxG': maxT - R,
        'top_shape': f'{top_shape[0]}/{top_shape[1]}', 'shape_frac': shape_frac,
        'top_extra': top_extra, 'extra_frac': extra_frac,
        'template_like': shape_frac >= 0.95 and extra_frac >= 0.95,
        'fee_unique': fee_unique, 'top_fee_frac': top_fee_frac,
        'fee_pct_mean': statistics.mean(tx_fee_pct[i] for i in idxs),
        'fee_pct_early': fp_early, 'fee_pct_later': fp_later,
        'delta_fee_pct': delta_fp,
        'mean_interval_span': mean_interval, 'max_interval_span': max_interval,
        'frac_slow95_span': frac_slow95,
        'mean_ntx_span': mean_ntx, 'frac_full95_span': frac_full95,
    })

print('\nclusters', len(clusters), flush=True)
# write cluster CSV
fields = list(clusters[0].keys())
with open(OUT_CLUSTERS, 'w', newline='') as fh:
    w = csv.DictWriter(fh, fieldnames=fields)
    w.writeheader()
    for c in sorted(clusters, key=lambda x: -x['n']):
        w.writerow(c)

def cstats(label, cs):
    if not cs: return None
    def mean_opt(key):
        vals = [c[key] for c in cs if c[key] is not None]
        return statistics.mean(vals) if vals else None
    def med_opt(key):
        vals = [c[key] for c in cs if c[key] is not None]
        return statistics.median(vals) if vals else None
    out = {
        'label': label, 'n_clusters': len(cs), 'n_txs': sum(c['n'] for c in cs),
        'median_span': statistics.median(c['span'] for c in cs),
        'mean_fee_pct': round(mean_opt('fee_pct_mean'), 4) if mean_opt('fee_pct_mean') is not None else None,
        'median_fee_pct': round(med_opt('fee_pct_mean'), 4) if med_opt('fee_pct_mean') is not None else None,
        'mean_delta_fee_pct': round(mean_opt('delta_fee_pct'), 4) if mean_opt('delta_fee_pct') is not None else None,
        'mean_interval_span': round(mean_opt('mean_interval_span'), 2) if mean_opt('mean_interval_span') is not None else None,
        'mean_frac_slow95': round(mean_opt('frac_slow95_span'), 4) if mean_opt('frac_slow95_span') is not None else None,
        'mean_frac_full95': round(mean_opt('frac_full95_span'), 4) if mean_opt('frac_full95_span') is not None else None,
    }
    print(out, flush=True)
    return out

print('\ncluster groups:', flush=True)
groups = {}
groups['large_n>=1000'] = cstats('n>=1000', [c for c in clusters if c['n'] >= 1000])
groups['large_n>=100'] = cstats('n>=100', [c for c in clusters if c['n'] >= 100])
groups['long_span>=10_n>=10'] = cstats('span>=10,n>=10', [c for c in clusters if c['span'] >= 10 and c['n'] >= 10])
groups['template_like_n>=10'] = cstats('template,n>=10', [c for c in clusters if c['template_like'] and c['n'] >= 10])
groups['mixed_n>=10'] = cstats('mixed,n>=10', [c for c in clusters if (not c['template_like']) and c['n'] >= 10])
groups['all_n>=10'] = cstats('all n>=10', [c for c in clusters if c['n'] >= 10])

# correlations across clusters with n>=10
def corr(xs, ys):
    n = len(xs)
    if n < 3: return None
    mx = statistics.mean(xs); my = statistics.mean(ys)
    num = sum((x-mx)*(y-my) for x, y in zip(xs, ys))
    dx = math.sqrt(sum((x-mx)**2 for x in xs)); dy = math.sqrt(sum((y-my)**2 for y in ys))
    return num/(dx*dy) if dx and dy else None
cs10 = [c for c in clusters if c['n'] >= 10]
corrs = {}
for name, key in [('span_vs_mean_interval', 'mean_interval_span'),
                  ('span_vs_frac_slow95', 'frac_slow95_span'),
                  ('span_vs_frac_full95', 'frac_full95_span'),
                  ('span_vs_fee_pct', 'fee_pct_mean'),
                  ('span_vs_delta_fee_pct', 'delta_fee_pct')]:
    pairs = [(c['span'], c[key]) for c in cs10 if c[key] is not None]
    if len(pairs) >= 3:
        corrs[name] = round(corr([p[0] for p in pairs], [p[1] for p in pairs]), 4)
print('correlations n>=10 clusters:', corrs, flush=True)

# top clusters details
print('\ntop clusters:', flush=True)
top_details = []
for c in sorted(clusters, key=lambda x: -x['n'])[:15]:
    d = {k: c[k] for k in ['R','n','nblocks','span','minG','maxG','top_shape','shape_frac',
                           'extra_frac','template_like','fee_unique','top_fee_frac','fee_pct_mean',
                           'fee_pct_early','fee_pct_later','delta_fee_pct','mean_interval_span',
                           'frac_slow95_span','mean_ntx_span','frac_full95_span']}
    top_details.append(d)
    print(d, flush=True)

# block stats global: interval/ntx distributions + slow/full fraction
out = {
    'blocks': {'n': len(heights), 'interval_median': int_med, 'interval_p90': int_p90,
               'interval_p95': int_p95, 'interval_p99': int_p99,
               'ntx_median': ntx_med, 'ntx_p90': ntx_p90, 'ntx_p95': ntx_p95, 'ntx_p99': ntx_p99},
    'G_bins': gbin_out,
    'clusters_total': len(clusters),
    'groups': groups,
    'correlations': corrs,
    'top_clusters': top_details,
}
with open(OUT_JSON, 'w') as fh:
    json.dump(out, fh, indent=2)
print('\nwrote', OUT_JSON, OUT_CLUSTERS, flush=True)
