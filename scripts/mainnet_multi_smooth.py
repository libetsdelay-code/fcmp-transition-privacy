import csv, sys, time
sys.path.insert(0, '/root')
import migration_rho as mr
labels=['recent100k','w3750','w3550','w3350','w3150']
rpc='http://127.0.0.1:18081'
t0=time.time()
print('fetching mainnet output distribution...', flush=True)
tip, from_h, cum = mr.fetch_birth_counts(rpc, 1220516)
ages, counts = mr.birth_counts_to_groups(tip, from_h, cum)
N=sum(counts)
print('tip',tip,'N',N,'ages',len(ages),'elapsed',round(time.time()-t0,1),flush=True)
for label in labels:
    pi=mr.make_csv_prior(f'/root/fS_age_blocks_smooth_{label}.csv')
    w=[pi(a) for a in ages]
    Z=sum(counts[i]*w[i] for i in range(len(ages)))
    wmax=max((w[i] for i in range(len(ages)) if counts[i]>0), default=0.0)
    beta=wmax/Z if Z>0 else 0.0
    rows=[]
    # cumulative counts and weighted sums and prefix max weights for oracle
    # compute for each a
    for a in mr.ADOPTION_SWEEP:
        target=a*N
        acc=0.0; Zo=0.0; wmaxo=0.0
        for i in range(len(ages)):
            if acc>=target: break
            acc+=counts[i]
            Zo+=counts[i]*w[i]
            if counts[i]>0 and w[i]>wmaxo: wmaxo=w[i]
        beta_o=wmaxo/Zo if Zo>0 else 0.0
        rows.append([a,N,f'{1/beta if beta>0 else float("inf"):.1f}',f'{N*beta:.4f}',
                     f'{1/beta_o if beta_o>0 else float("inf"):.1f}',f'{N*beta_o:.4f}',int(round(acc))])
    out=f'/root/rho_mainnet_fS_smooth_{label}.csv'
    with open(out,'w',newline='') as fh:
        wri=csv.writer(fh)
        wri.writerow(['adoption_a','N_t','A_inf_realistic','rho_realistic','A_inf_oracle','rho_oracle','n_eligible'])
        wri.writerows(rows)
    r=rows[0]
    print(label,'A_inf_real',r[2],'rho_real',r[3],'oracle',r[4],'gap',round(float(r[2])/float(r[4]),2),'elapsed',round(time.time()-t0,1),flush=True)
print('DONE',flush=True)
