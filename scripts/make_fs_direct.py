# Container paths: reads /data/fs_direct_smooth.csv, /data/decoy_samples_2m.bin, /data/rings_100k.csv.
import csv, os, bisect
from array import array
with open('/data/decoy_samples_2m.bin','rb') as fh:
    dec=array('Q'); dec.fromfile(fh, os.path.getsize('/data/decoy_samples_2m.bin')//8)
rows=list(csv.DictReader(open('/data/fs_direct_smooth.csv')))
s=[float(r['s']) for r in rows]; F=[float(r['beta2']) for r in rows]
F=[min(1.0,max(0.0,x)) for x in F]
for i in range(1,len(F)):
    if F[i]<F[i-1]: F[i]=F[i-1]
F[0]=0.0; F[-1]=1.0
def q_age(x):
    idx=int(round(x*(len(dec)-1))); idx=min(max(idx,0),len(dec)-1); return int(dec[idx])
agg={}
for i in range(len(s)-1):
    mass=F[i+1]-F[i]
    if mass<=0: continue
    a0=q_age(s[i]); a1=q_age(s[i+1]); mid=int(round((a0+a1)/2.0))
    if mid<1: mid=1
    agg[mid]=agg.get(mid,0.0)+mass
ages=sorted(agg); tot=sum(agg.values())
with open('/data/fS_age_blocks_direct.csv','w',newline='') as fh:
    w=csv.writer(fh); w.writerow(['age_blocks','fS_pmf'])
    for a in ages: w.writerow([a, f'{agg[a]/tot:.10e}'])
print('wrote direct age prior rows', len(ages), 'range', ages[0], ages[-1], 'sum', tot)
# validate mixture vs observed rings
obs=[]
with open('/data/rings_100k.csv') as fh:
    rd=csv.reader(fh); next(rd)
    for row in rd: obs.extend(int(x) for x in row[2].split())
obs.sort()
cum=[]; c=0.0
for a in ages: c+=agg[a]/tot; cum.append(c)
def dec_cdf(x): return bisect.bisect_right(dec,x)/len(dec)
def fs_cdf(x):
    i=bisect.bisect_right(ages,x); return cum[i-1] if i>0 else 0.0
def mix_q(p):
    lo,hi=1,3000000
    while lo<hi:
        mid=(lo+hi)//2
        if 15/16*dec_cdf(mid)+1/16*fs_cdf(mid) >= p: hi=mid
        else: lo=mid+1
    return lo
print('observed q:', {p: obs[int(p*(len(obs)-1))] for p in [0.1,0.25,0.5,0.75,0.9,0.95,0.99]})
print('pred mix q:', {p: mix_q(p) for p in [0.1,0.25,0.5,0.75,0.9,0.95,0.99]})
