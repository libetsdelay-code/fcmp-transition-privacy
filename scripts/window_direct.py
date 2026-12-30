import argparse, bisect, csv, json, os, random, sys, time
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

ap=argparse.ArgumentParser()
ap.add_argument('rings_csv')
ap.add_argument('out_csv')
ap.add_argument('--decoy-n', type=int, default=1000000)
ap.add_argument('--seed', type=int, default=314)
ap.add_argument('--rct-cache', default='/root/rct_offsets_cache.bin')
args=ap.parse_args()

ages=[]; spend_heights=[]
with open(args.rings_csv) as fh:
    rd=csv.reader(fh); next(rd, None)
    for row in rd:
        if len(row) >= 3:
            spend_heights.append(int(row[0]))
            ages.extend(int(x) for x in row[2].split())
ages.sort()
ref_tip=max(spend_heights)
print('rings ages',len(ages),'ref_tip',ref_tip,flush=True)

with open(args.rct_cache,'rb') as fh:
    rct=array('Q'); rct.fromfile(fh, os.path.getsize(args.rct_cache)//8)
rct_win=rct[:ref_tip+1]
picker=GammaPicker(rct_win)
random.seed(args.seed)
dec=[]
while len(dec) < args.decoy_n:
    b=picker.pick_block()
    if b is not None:
        dec.append(ref_tip - b)
dec.sort()
print('decoy',len(dec),'min/max',dec[0],dec[-1],flush=True)

M=2000
ss=[i/(M-1)*0.9999 for i in range(M)]
def dec_q(p):
    i=int(round(p*(len(dec)-1))); return dec[min(max(i,0),len(dec)-1)]
def obs_cdf(x): return bisect.bisect_right(ages,x)/len(ages)
Fr=[0.0]
for i in range(1,M):
    s=ss[i]; a=dec_q(s)
    Fr.append(16*obs_cdf(a)-15*s)
Fp=pava(Fr)
Fp=[min(1.0,max(0.0,x)) for x in Fp]
Fp[0]=0.0; Fp[-1]=min(Fp[-1],1.0)
if Fp[-1] < 1.0:
    # add tail mass to 1 at s=1 for MAP; PAVA CDF may end below 1
    pass
with open(args.out_csv,'w',newline='') as fh:
    w=csv.writer(fh); w.writerow(['s','Fs'])
    for s,f in zip(ss,Fp): w.writerow([f'{s:.8f}',f'{f:.10f}'])
succ=map_success(ss,Fp)
print('PAVA MAP attack %.3f%% eff %.3f tail>0.8 %.4f tail>0.9 %.4f end %.4f' % (
    100*succ, 1/succ if succ>0 else 0,
    1-Fp[int(0.8*(M-1))], 1-Fp[int(0.9*(M-1))], Fp[-1]), flush=True)
print('wrote',args.out_csv,flush=True)
