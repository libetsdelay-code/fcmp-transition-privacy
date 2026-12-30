import csv, sys, os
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
for p in sorted(sys.argv[1:]):
    d=list(csv.DictReader(open(p))); s=[float(r['s']) for r in d]
    print(os.path.basename(p))
    for col in ['raw','beta2']:
        F=[float(r[col]) for r in d]; succ=map_success(s,F)
        print(f"  {col}: attack={100*succ:.3f}% eff={1/succ:.3f} tail>0.8={1-F[int(0.8*10000)]:.4f} tail>0.9={1-F[int(0.9*10000)]:.4f}")
