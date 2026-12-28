# Container paths: /data/rings_100k.csv, /data/decoy_samples_2m.bin. Writes /data/direct_pava.csv.
import csv, bisect, os
from array import array
with open('/data/decoy_samples_2m.bin','rb') as fh:
    dec=array('Q'); dec.fromfile(fh, os.path.getsize('/data/decoy_samples_2m.bin')//8)
obs=[]
with open('/data/rings_100k.csv') as fh:
    rd=csv.reader(fh); next(rd)
    for row in rd:
        obs.extend(int(x) for x in row[2].split())
obs.sort(); n=len(obs)
def dec_q(p):
    i=int(round(p*(len(dec)-1))); return dec[min(max(i,0),len(dec)-1)]
def obs_cdf(x): return bisect.bisect_right(obs,x)/n

# grid in s, 2000 points from 0 to 0.9999
M=2000
ss=[i/(M-1)*0.9999 for i in range(M)]
ages=[0 if s==0 else dec_q(s) for s in ss]
Fr=[0.0]+[16*obs_cdf(ages[i])-15*ss[i] for i in range(1,M)]
# clamp negative? PAVA nondecreasing on [0,1]; weight intervals? simple unweighted PAVA
def pava(y):
    # returns nondecreasing isotonic fit minimizing sum (y_i - x_i)^2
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
# Better PAVA with weights = dx intervals? approximate unweighted
Fp=pava(Fr)
# clip to [0,1], set endpoints
Fp=[min(1.0,max(0.0,x)) for x in Fp]
Fp[0]=0.0; Fp[-1]=min(Fp[-1],1.0)
# force final to 1? tail mass beyond max s unknown; see value
print('raw Fr min/max/end', min(Fr), max(Fr), Fr[-1])
print('PAVA end', Fp[-1], 'at s .5/.8/.9/.95/.99', [Fp[int(p*(M-1))] for p in [0.1,0.25,0.5,0.75,0.9,0.95,0.99]])
# MAP success in s-space (uniform decoy), grid ss with Fp
def map_succ(s,F):
    ints=[]
    for i in range(1,len(s)):
        dx=s[i]-s[i-1]
        if dx<=0: continue
        dens=(F[i]-F[i-1])/dx
        ints.append((dens,dx,F[i]-F[i-1]))
    # include tail beyond s[-1]? if F[-1]<1, mass (1-F[-1]) at infinite density 0? For CDF support max s=1; assume mass to 1 with density (1-F[-1])/(1-s[-1])
    if F[-1] < 1.0:
        dx=1.0-s[-1]
        if dx>1e-12:
            ints.append(((1.0-F[-1])/dx, dx, 1.0-F[-1]))
    ints.sort(key=lambda t:t[0])
    succ=0.0; below=0.0; k=0
    while k<len(ints):
        j=k; d0=ints[k][0]
        while j<len(ints) and abs(ints[j][0]-d0)<1e-12: j+=1
        for t in range(k,j):
            succ += ints[t][2]*(below**15)
        for t in range(k,j):
            below += ints[t][1]
        k=j
    return succ
succ=map_succ(ss,Fp)
print('PAVA MAP attack', 100*succ, 'eff', 1/succ)
# Also raw Fr clamped monotone? compute quantiles from Fp
for p in [0.1,0.25,0.5,0.75,0.9,0.95,0.99,0.999]:
    j=next((i for i,v in enumerate(Fp) if v>=p), M-1)
    print('q',p,'s',ss[j],'age',ages[j])
with open('/data/direct_pava.csv','w',newline='') as fh:
    w=csv.writer(fh); w.writerow(['s','Fs'])
    for s,f in zip(ss,Fp): w.writerow([f'{s:.8f}', f'{f:.10f}'])
