import csv,gzip,random,statistics as st
from collections import defaultdict,Counter
random.seed(1)
H={int(r['height']):(int(r['timestamp']),int(r['num_txes'])) for r in csv.DictReader(open('results/blocks_full.csv'))}
C=defaultdict(Counter); S=defaultdict(Counter)
for r in csv.DictReader(gzip.open('results/g_dist_full.csv.gz','rt')):
    R=int(r['R']);C[R][int(r['T'])]+=1;S[R][(r['nin'],r['nout'])]+=1
def pear(a,b):
    ma,mb=st.mean(a),st.mean(b);s=lambda x,m:sum((i-m)**2 for i in x)**.5
    d=s(a,ma)*s(b,mb);return sum((i-ma)*(j-mb) for i,j in zip(a,b))/d if d else 0
rows=[]
for R,c in C.items():
    n=sum(c.values());T0,T1=min(c),max(c)
    if n<100 or T1-T0+1<10: continue
    rg=[B for B in range(T0+1,T1) if B in H and B-1 in H]   # drop partial end blocks
    y=[c[B] for B in rg];dt=[H[B][0]-H[B-1][0] for B in rg]
    # saturated = block tx count sits within 3% of the max seen in the +-50 block neighbourhood
    sat=sum(H[B][1]>=.97*max(H[b][1] for b in range(B-50,B+51) if b in H) for B in rg)/len(rg)
    share=sum(y)/max(1,sum(H[B][1] for B in rg)); sh=dt[:];random.shuffle(sh)
    rows.append((R,n,T1-T0+1,pear(y,dt),pear(y,sh),sat,share,S[R].most_common(1)[0][0],n/max(1,(H[T1][0]-H[T0-1][0])/60)))
print("clusters n>=100 span>=10:",len(rows),"txs",sum(r[1] for r in rows))
for lab,f in(("steady (r>0.9, sat<20%)",lambda r:r[3]>.9 and r[5]<.2),("saturated (sat>=50%)",lambda r:r[5]>=.5)):
    q=[r for r in rows if f(r)];print(lab,len(q),"clusters",sum(r[1] for r in q),"txs")
q=[r for r in rows if not(r[3]>.9 and r[5]<.2) and r[5]<.5];print("neither",len(q),sum(r[1] for r in q))
print("control: shuffled intervals r>0.9:",sum(r[4]>.9 for r in rows))
print("steady clusters: R,n,span,r,r_shuffled,sat,share,shape,tx/min")
for r in sorted([r for r in rows if r[3]>.9 and r[5]<.2],key=lambda r:-r[1])[:14]:print(r[0],r[1],r[2],*(round(x,2) for x in r[3:7]),r[7],round(r[8],1))
