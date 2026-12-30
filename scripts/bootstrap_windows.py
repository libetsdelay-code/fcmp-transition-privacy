import argparse, bisect, csv, os, random, sys, time
from array import array

sys.path.insert(0, '/root')
from patra_sen_fspend import GammaPicker

def pava(y):
    vals=[]; wts=[]; starts=[]; ends=[]
    for i,v in enumerate(y):
        vals.append(v); wts.append(1.0); starts.append(i); ends.append(i)
        while len(vals)>=2 and vals[-2] > vals[-1]:
            v2=vals.pop(); w2=wts.pop(); s2=starts.pop(); e2=ends.pop()
            v1=vals.pop(); w1=wts.pop(); s1=starts.pop(); e1=ends.pop()
            vals.append((v1*w1+v2*w2)/(w1+w2)); wts.append(w1+w2); starts.append(s1); ends.append(e2)
    out=[0.0]*len(y)
    for v,s,e in zip(vals,starts,ends):
        for i in range(s,e+1): out[i]=v
    return out

def map_success(s,F):
    F=[min(1.0,max(0.0,x)) for x in F]
    for i in range(1,len(F)):
        if F[i]<F[i-1]: F[i]=F[i-1]
    ints=[]
    for i in range(1,len(s)):
        dx=s[i]-s[i-1]
        if dx<=0: continue
        ints.append(((F[i]-F[i-1])/dx, dx, F[i]-F[i-1]))
    ints.sort(key=lambda t:t[0])
    succ=0.0; below=0.0; k=0; n=len(ints)
    while k<n:
        j=k; d0=ints[k][0]
        while j<n and abs(ints[j][0]-d0)<1e-12: j+=1
        for t in range(k,j): succ += ints[t][2]*(below**15)
        for t in range(k,j): below += ints[t][1]
        k=j
    return succ

def smooth_cdf(s,F,win=21):
    # smooth interval density with moving average, normalize to 1 over [0,1]
    M=len(s); dens=[]
    for i in range(1,M):
        dx=s[i]-s[i-1]
        dens.append((F[i]-F[i-1])/dx if dx>0 else 0.0)
    n=len(dens); sm=[0.0]*n; half=win//2
    prefix=[0.0]
    for d in dens: prefix.append(prefix[-1]+d)
    for i in range(n):
        a=max(0,i-half); b=min(n,i+half+1)
        sm[i]=(prefix[b]-prefix[a])/(b-a)
    # tail mass beyond s[-1] (if any) spread over last interval? add to last
    total=sum(dens[i]*(s[i+1]-s[i]) for i in range(n))
    missing=max(0.0,1.0-total)
    if missing>0:
        sm[-1] += missing/(s[-1]-s[-2]) if s[-1]>s[-2] else 0.0
    mass=sum(sm[i]*(s[i+1]-s[i]) for i in range(n))
    if mass<=0: return F[:]
    out=[0.0]*M; c=0.0
    for i in range(n):
        c += sm[i]*(s[i+1]-s[i])/mass
        out[i+1]=c
    return out

ap=argparse.ArgumentParser()
ap.add_argument('label')
ap.add_argument('rings_csv')
ap.add_argument('--boots', type=int, default=100)
ap.add_argument('--grid', type=int, default=1000)
ap.add_argument('--decoy-n', type=int, default=1000000)
ap.add_argument('--out-dir', default='/root/boot')
ap.add_argument('--rct-cache', default='/root/rct_offsets_cache.bin')
args=ap.parse_args()
os.makedirs(args.out_dir, exist_ok=True)

rows=[]; spend=[]
with open(args.rings_csv) as fh:
    rd=csv.reader(fh); next(rd, None)
    for row in rd:
        if len(row) < 3: continue
        spend.append(int(row[0]))
        rows.append([int(x) for x in row[2].split()])
nrows=len(rows); ref_tip=max(spend)
print(args.label,'rows',nrows,'ref_tip',ref_tip,flush=True)

with open(args.rct_cache,'rb') as fh:
    rct=array('Q'); rct.fromfile(fh, os.path.getsize(args.rct_cache)//8)
picker=GammaPicker(rct[:ref_tip+1])
random.seed(314)
dec=[]
while len(dec) < args.decoy_n:
    b=picker.pick_block()
    if b is not None: dec.append(ref_tip - b)
dec.sort()
with open(os.path.join(args.out_dir, f'decoy_{args.label}.bin'),'wb') as fh:
    array('Q', dec).tofile(fh)
print('decoy',len(dec),flush=True)

M=args.grid
ss=[i/(M-1)*0.9999 for i in range(M)]
def dec_q(p):
    i=int(round(p*(len(dec)-1))); return dec[min(max(i,0),len(dec)-1)]
dq=[dec_q(s) for s in ss]
# precompute per-row bin indices (first grid point >= age); ages > dq[-1] ignored
row_bins=[]
for ages in rows:
    bins=[]
    for a in ages:
        j=bisect.bisect_left(dq, a)
        if j < M: bins.append(j)
    row_bins.append(bins)
print('precomputed bins',flush=True)

def eval_cdf(F):
    Fp=pava(F)
    Fp=[min(1.0,max(0.0,x)) for x in Fp]
    Fp[0]=0.0
    raw_attack=map_success(ss,Fp)
    raw_tail08=1-Fp[int(0.8*(M-1))]
    raw_tail09=1-Fp[int(0.9*(M-1))]
    Fs=smooth_cdf(ss,Fp)
    sm_attack=map_success(ss,Fs)
    sm_tail08=1-Fs[int(0.8*(M-1))]
    sm_tail09=1-Fs[int(0.9*(M-1))]
    return Fp, raw_attack, raw_tail08, raw_tail09, sm_attack, sm_tail08, sm_tail09

curves_path=os.path.join(args.out_dir, f'boot_curves_{args.label}.csv')
sum_path=os.path.join(args.out_dir, f'boot_summary_{args.label}.csv')
t0=time.time()
with open(curves_path,'w',newline='') as cf, open(sum_path,'w',newline='') as sf:
    cw=csv.writer(cf); cw.writerow(['b','s','Fs'])
    sw=csv.writer(sf); sw.writerow(['b','raw_attack','raw_tail08','raw_tail09','smooth_attack','smooth_tail08','smooth_tail09'])
    # point estimate (b=0, no resampling)
    counts=[0]*M
    for bins in row_bins:
        for j in bins: counts[j]+=1
    denom=nrows*16
    cum=0; Fr=[0.0]*M
    for j in range(M):
        cum+=counts[j]
        if j>0: Fr[j]=16*(cum/denom)-15*ss[j]
    Fp,a,b08,b09,sa,s08,s09=eval_cdf(Fr)
    sw.writerow([0,a*100,b08,b09,sa*100,s08,s09])
    for j in range(M): cw.writerow([0,f'{ss[j]:.6f}',f'{Fp[j]:.10f}'])
    rng=random.Random(7000+abs(hash(args.label))%1000)
    for b in range(1,args.boots+1):
        sample=[rng.randrange(nrows) for _ in range(nrows)]
        counts=[0]*M
        for idx in sample:
            for j in row_bins[idx]: counts[j]+=1
        denom=len(sample)*16
        cum=0; Fr=[0.0]*M
        for j in range(M):
            cum+=counts[j]
            if j>0: Fr[j]=16*(cum/denom)-15*ss[j]
        Fp,a,b08,b09,sa,s08,s09=eval_cdf(Fr)
        sw.writerow([b,a*100,b08,b09,sa*100,s08,s09])
        for j in range(M): cw.writerow([b,f'{ss[j]:.6f}',f'{Fp[j]:.10f}'])
        if b%10==0:
            print(args.label,'boot',b,'elapsed',round(time.time()-t0,1),flush=True)
print('wrote',curves_path,sum_path,'elapsed',round(time.time()-t0,1),flush=True)
