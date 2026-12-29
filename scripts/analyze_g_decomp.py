import csv, collections, statistics, sys
path = sys.argv[1] if len(sys.argv) > 1 else 'results/g_dist_large.csv'
summary_out = sys.argv[2] if len(sys.argv) > 2 else 'g_large_summary.json'
rows=list(csv.DictReader(open(path)))
for r in rows:
    for k in ['T','R','G','layers','nin','nout','fee','extra_len','unlock_time']:
        r[k]=int(r[k])
byR=collections.defaultdict(list)
for r in rows: byR[r['R']].append(r)
clusters=[]
for R,rs in byR.items():
    Ts=[r['T'] for r in rs]; Gs=[r['G'] for r in rs]
    shapes=collections.Counter((r['nin'],r['nout']) for r in rs)
    clusters.append({'R':R,'rs':rs,'n':len(rs),'nblocks':len(set(Ts)),'minT':min(Ts),'maxT':max(Ts),
                     'span':max(Ts)-min(Ts),'minG':min(Ts)-R,'maxG':max(Ts)-R,
                     'meanG':statistics.mean(Gs),'shapes':shapes})
# minG distribution
print('cluster minG distribution (clusters, txs):')
for k in sorted(set(c['minG'] for c in clusters)):
    cs=[c for c in clusters if c['minG']==k]
    if len(cs)>=5 or k<=5:
        print(' minG',k,'clusters',len(cs),'txs',sum(c['n'] for c in cs))
print('minG<=2 clusters',len([c for c in clusters if c['minG']<=2]),'txs',sum(c['n'] for c in clusters if c['minG']<=2))
print('minG>2 clusters',len([c for c in clusters if c['minG']>2]),'txs',sum(c['n'] for c in clusters if c['minG']>2))
# G>2 source breakdown
tx_by_R={}
for r in rows: tx_by_R.setdefault(r['R'],[]).append(r)
cat=collections.Counter()
for r in rows:
    c=next(c for c in clusters if c['R']==r['R'])
    if r['G']<=2:
        cat['G<=2']+=1
    else:
        if c['minG']==1: cat['G>2 from minG=1 cluster (broadcast spread)']+=1
        elif c['minG']==2: cat['G>2 from minG=2 cluster']+=1
        else: cat['G>2 from minG>2 cluster (stale anchor)']+=1
print('\nG source categories:')
for k,v in cat.items(): print(f' {k}: {v} ({100*v/len(rows):.2f}%)')
# all txs in minG>2 clusters
stale=[c for c in clusters if c['minG']>2]
print('\nminG>2 top clusters:')
for c in sorted(stale,key=lambda x:-x['n'])[:10]:
    print(f" R={c['R']} n={c['n']} blocks={c['nblocks']} T={c['minT']}..{c['maxT']} minG={c['minG']} maxG={c['maxG']} shapes={dict(c['shapes'].most_common(2))}")
# long-span minG=1 clusters
long=[c for c in clusters if c['minG']==1 and c['n']>=10 and c['span']>=10]
print('\nminG=1 clusters n>=10 span>=10: clusters',len(long),'txs',sum(c['n'] for c in long),'frac',sum(c['n'] for c in long)/len(rows))
for c in sorted(long,key=lambda x:-x['n'])[:10]:
    print(f" R={c['R']} n={c['n']} blocks={c['nblocks']} T={c['minT']}..{c['maxT']} span={c['span']} shapes={dict(c['shapes'].most_common(3))}")
# top clusters details: fees, extra_len, unlock, per-block
print('\ntop clusters details:')
for R in [3105584,3106033,3106267]:
    rs=byR[R]; c=next(c for c in clusters if c['R']==R)
    fees=collections.Counter(r['fee'] for r in rs); extra=collections.Counter(r['extra_len'] for r in rs); unl=collections.Counter(r['unlock_time'] for r in rs)
    print(f"R={R} n={c['n']} blocks={c['nblocks']} span={c['span']} G={c['minG']}..{c['maxG']} shapes={dict(c['shapes'])}")
    print('  fees top',fees.most_common(3),'extra_len top',extra.most_common(3),'unlock top',unl.most_common(3))
    # per block count range
    bc=collections.Counter(r['T'] for r in rs)
    print('  txs/block min/max/median',min(bc.values()),max(bc.values()),statistics.median(bc.values()),'nblocks',len(bc))
# same-block tip clusters stats
same=[c for c in clusters if c['nblocks']==1 and c['minG']<=2]
print('\nsame-block tip clusters n>=10:',len([c for c in same if c['n']>=10]),'txs',sum(c['n'] for c in same if c['n']>=10))
# block-level: how many blocks have multiple distinct R? (soup)
block_R=collections.defaultdict(set)
for r in rows: block_R[r['T']].add(r['R'])
multi=[len(v) for v in block_R.values()]
print('blocks',len(multi),'mean distinct R per block',round(statistics.mean(multi),2),'median',statistics.median(multi),'max',max(multi),'blocks with >=2 R',sum(1 for x in multi if x>=2))
# write summary json
import json
summary={
 'n_txs':len(rows),'n_blocks':len(block_R),'T_range':[min(r['T'] for r in rows), max(r['T'] for r in rows)],
 'G_counts':dict(collections.Counter(r['G'] for r in rows)),
 'G_categories':dict(cat),
 'clusters_total':len(clusters),
 'clusters_minG_le2':len([c for c in clusters if c['minG']<=2]),
 'txs_minG_le2':sum(c['n'] for c in clusters if c['minG']<=2),
 'clusters_minG_gt2':len(stale),
 'txs_minG_gt2':sum(c['n'] for c in stale),
 'long_minG1_clusters':len(long),'long_minG1_txs':sum(c['n'] for c in long),
 'top_clusters':[{'R':c['R'],'n':c['n'],'nblocks':c['nblocks'],'minT':c['minT'],'maxT':c['maxT'],'span':c['span'],'minG':c['minG'],'maxG':c['maxG'],'shapes':{f'{k[0]}in/{k[1]}out':v for k,v in c['shapes'].most_common()}} for c in sorted(clusters,key=lambda x:-x['n'])[:10]]
}
json.dump(summary,open(summary_out,'w'),indent=2)
print('\nwrote summary json')
