import csv, collections, statistics, json, sys

path = sys.argv[1] if len(sys.argv) > 1 else 'results/g_dist_large.csv'
cluster_out = sys.argv[2] if len(sys.argv) > 2 else 'g_clusters_large.csv'
rows=list(csv.DictReader(open(path)))
for r in rows:
    for k in ['T','R','G','layers','nin','nout','fee','extra_len','unlock_time']:
        r[k]=int(r[k])
print('n',len(rows),'T range',min(r['T'] for r in rows),max(r['T'] for r in rows),'blocks',len(set(r['T'] for r in rows)))
print('layers',collections.Counter(r['layers'] for r in rows))
print('shapes top',collections.Counter((r['nin'],r['nout']) for r in rows).most_common(10))
G=[r['G'] for r in rows]
def pct(xs,p):
    xs=sorted(xs); return xs[int(round(p*(len(xs)-1)))]
print('G min/max/mean/median',min(G),max(G),round(statistics.mean(G),3),statistics.median(G))
print('G quantiles', {p:pct(G,p) for p in [0.01,0.05,0.1,0.25,0.5,0.75,0.9,0.95,0.99,0.999]})
print('G top', collections.Counter(G).most_common(20))
# group by R
byR=collections.defaultdict(list)
for r in rows: byR[r['R']].append(r)
print('unique R',len(byR),'cluster size dist',collections.Counter(len(v) for v in byR.values()).most_common(15))
# cluster stats
clusters=[]
for R,rs in byR.items():
    Ts=[r['T'] for r in rs]; Gs=[r['G'] for r in rs]
    minT=min(Ts); maxT=max(Ts); span=maxT-minT; minG=minT-R; maxG=maxT-R
    shapes=collections.Counter((r['nin'],r['nout']) for r in rs)
    clusters.append({'R':R,'n':len(rs),'nblocks':len(set(Ts)),'minT':minT,'maxT':maxT,'span':span,
                     'minG':minG,'maxG':maxG,'meanG':statistics.mean(Gs),
                     'shapes':shapes,'topshape':shapes.most_common(1)[0][0],
                     'shape_n':shapes.most_common(1)[0][1]})
# classify
same_block_tip=[]; multiblock=[]; stale_singleblock=[]; singleton=[]
for c in clusters:
    if c['n']==1: singleton.append(c)
    elif c['nblocks']==1 and c['minG']<=2: same_block_tip.append(c)  # same-block, R=T-1 or T-2
    elif c['nblocks']==1: stale_singleblock.append(c)
    else: multiblock.append(c)
print('\ncluster classes:')
for name,cs in [('singleton',singleton),('same_block_tip',same_block_tip),('stale_singleblock',stale_singleblock),('multiblock',multiblock)]:
    print(name,'clusters',len(cs),'txs',sum(c['n'] for c in cs))
print('\ntop 25 clusters by n:')
for c in sorted(clusters,key=lambda x:-x['n'])[:25]:
    print(f"R={c['R']} n={c['n']} blocks={c['nblocks']} T={c['minT']}..{c['maxT']} span={c['span']} G={c['minG']}..{c['maxG']} shapes={dict(c['shapes'].most_common(3))}")
# G distribution for txs in multiblock / stale singleblock / tip / singleton
def gstats(rs,label):
    gs=[r['G'] for r in rs]
    print(f"{label}: n={len(gs)} mean={statistics.mean(gs) if gs else 0:.2f} median={statistics.median(gs) if gs else 0} p90={pct(gs,.9) if gs else 0} p99={pct(gs,.99) if gs else 0} max={max(gs) if gs else 0}")
all_tx=rows
gstats(all_tx,'all')
for name,cs in [('singleton',singleton),('same_block_tip',same_block_tip),('stale_singleblock',stale_singleblock),('multiblock',multiblock)]:
    rs=[r for c in cs for r in byR[c['R']]]
    gstats(rs,name)
# fraction of txs in shared stale / batch clusters
stale_R={c['R'] for c in clusters if c['nblocks']>=2 or c['minG']>2}
batch_R={c['R'] for c in clusters if c['n']>=10 and c['nblocks']>=2}
batch_anyR={c['R'] for c in clusters if c['n']>=10}
print('\nstale R (multi-block or minG>2): clusters',len(stale_R),'txs',sum(len(byR[R]) for R in stale_R),'frac',sum(len(byR[R]) for R in stale_R)/len(rows))
print('batch R (n>=10, multiblock): clusters',len(batch_R),'txs',sum(len(byR[R]) for R in batch_R),'frac',sum(len(byR[R]) for R in batch_R)/len(rows))
print('shared R n>=10 any: clusters',len(batch_anyR),'txs',sum(len(byR[R]) for R in batch_anyR),'frac',sum(len(byR[R]) for R in batch_anyR)/len(rows))
# G decomposition for batch clusters: minG vs span
for c in sorted([c for c in clusters if c['n']>=10 and c['nblocks']>=2], key=lambda x:-x['n'])[:10]:
    print('batch',c['R'],'n',c['n'],'minG',c['minG'],'span',c['span'],'nblocks',c['nblocks'],'shape',c['topshape'],'shape_frac',round(c['shape_n']/c['n'],3))
# per-tx G categories
cat=collections.Counter()
for r in rows:
    g=r['G']
    if g==1: cat['1']+=1
    elif g==2: cat['2']+=1
    elif g<=13: cat['3-13']+=1
    else: cat['>13']+=1
print('\nG categories',cat, {k:round(v/len(rows)*100,2) for k,v in cat.items()})
# write cluster summary csv
with open(cluster_out,'w',newline='') as fh:
    w=csv.writer(fh); w.writerow(['R','n_txs','n_blocks','minT','maxT','span','minG','maxG','meanG','top_nin','top_nout','top_shape_n'])
    for c in sorted(clusters,key=lambda x:-x['n']):
        w.writerow([c['R'],c['n'],c['nblocks'],c['minT'],c['maxT'],c['span'],c['minG'],c['maxG'],f"{c['meanG']:.3f}",c['topshape'][0],c['topshape'][1],c['shape_n']])
print('wrote clusters csv')
