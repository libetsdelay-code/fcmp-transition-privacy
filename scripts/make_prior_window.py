import csv, os, sys
from array import array
label=sys.argv[1]
dec_path=f'/root/boot/decoy_{label}.bin'
curve_path=f'/root/boot/fs_direct_100k_{label}.csv'
out_path=f'/root/boot/fS_age_blocks_{label}.csv'
with open(dec_path,'rb') as fh:
    dec=array('Q'); dec.fromfile(fh, os.path.getsize(dec_path)//8)
# dec saved sorted in bootstrap script
rows=list(csv.DictReader(open(curve_path)))
s=[float(r['s']) for r in rows]; F=[float(r['beta2']) for r in rows]
F=[min(1.0,max(0.0,x)) for x in F]
for i in range(1,len(F)):
    if F[i]<F[i-1]: F[i]=F[i-1]
F[0]=0.0; F[-1]=1.0
def q_age(x):
    i=int(round(x*(len(dec)-1))); return int(dec[min(max(i,0),len(dec)-1)])
agg={}
for i in range(len(s)-1):
    mass=F[i+1]-F[i]
    if mass<=0: continue
    a0=q_age(s[i]); a1=q_age(s[i+1]); mid=int(round((a0+a1)/2.0))
    if mid<1: mid=1
    agg[mid]=agg.get(mid,0.0)+mass
ages=sorted(agg); tot=sum(agg.values())
with open(out_path,'w',newline='') as fh:
    w=csv.writer(fh); w.writerow(['age_blocks','fS_pmf'])
    for a in ages: w.writerow([a,f'{agg[a]/tot:.10e}'])
print(label,'wrote',len(ages),'rows',out_path,'age range',ages[0],ages[-1])
