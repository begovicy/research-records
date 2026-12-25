"""Offline constant-efficiency storage peak-cap feasibility benchmark."""
import csv,datetime,hashlib,json,sys,time
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parent
local=ROOT.parent/"R005-structural-solver-audit"/"_deps"
if local.exists():sys.path.insert(0,str(local))
import scipy
from scipy.optimize import linprog
from scipy.sparse import coo_matrix

ETA=.95
SEED=2026122514
NAMES=("prefix","scalar","highs")

def maximum_soc(l,g,C,P,s0,vector):
    excess=np.maximum(l-g,0)
    if excess.max()>P+1e-10:return None
    a=ETA*np.minimum(P,np.maximum(g-l,0))-excess/ETA
    if vector:
        cs=np.cumsum(a)
        s=cs+np.minimum(s0,C-np.maximum.accumulate(np.maximum(cs,0)))
    else:
        s=np.empty(len(l));cur=s0
        for i,v in enumerate(a):
            cur=min(C,cur+float(v));s[i]=cur
    return s

def feasible(l,g,C,P,s0,vector):
    s=maximum_soc(l,g,C,P,s0,vector)
    return s is not None and s.min()>=-1e-10 and s[-1]>=s0-1e-10

def bisect(l,C,P,vector):
    s0=C/2;lo=0.;hi=float(l.max());tol=1e-8*max(1.,hi)
    assert feasible(l,hi,C,P,s0,vector)
    for _ in range(64):
        if hi-lo<=tol:break
        mid=(hi+lo)/2
        if feasible(l,mid,C,P,s0,vector):hi=mid
        else:lo=mid
    hi=min(float(l.max()),hi+2*tol)
    s=maximum_soc(l,hi,C,P,s0,vector)
    delta=np.diff(np.r_[s0,s]);c=np.maximum(delta,0)/ETA;d=np.maximum(-delta,0)*ETA
    return hi,c,d,s

def lp(l,C,P):
    n=len(l);k=np.arange(n);ones=np.ones(n)
    peak=3*n
    r=np.concatenate([k,k,k,k[1:]])
    c=np.concatenate([k,k+n,k+2*n,k[:-1]+2*n])
    v=np.concatenate([-ETA*ones,ones/ETA,ones,-ones[1:]])
    eq=coo_matrix((v,(r,c)),shape=(n,3*n+1)).tocsr()
    b=np.zeros(n);b[0]=C/2
    rr=np.concatenate([k,k,k,k+n,k+n])
    cc=np.concatenate([k,k+n,np.full(n,peak),k,k+n])
    vv=np.concatenate([ones,-ones,-ones,-ones,ones])
    ub=coo_matrix((vv,(rr,cc)),shape=(2*n,3*n+1)).tocsr()
    obj=np.zeros(3*n+1);obj[-1]=1
    bounds=[(0,P)]*(2*n)+[(0,C)]*(n-1)+[(C/2,C),(0,None)]
    res=linprog(obj,A_ub=ub,b_ub=np.r_[-l,l],A_eq=eq,b_eq=b,bounds=bounds,method="highs")
    if not res.success:raise RuntimeError(res.message)
    x=res.x;return float(x[-1]),x[:n],x[n:2*n],x[2*n:3*n]

def check(l,C,P,z):
    g,c,d,s=z;grid=l+c-d
    errors={
       "balance":float(np.max(np.abs(np.diff(np.r_[C/2,s])-ETA*c+d/ETA))),
       "power":float(max(0,np.max(c-P),np.max(d-P),-np.min(c),-np.min(d))),
       "soc":float(max(0,-np.min(s),np.max(s-C),C/2-s[-1])),
       "grid":float(max(0,np.max(grid-g),-np.min(grid))),
    }
    assert max(errors.values())<=5e-7*max(1.,C,P,float(l.max())),errors
    return errors

def load():
    q=ROOT.parent/"R012-peak-reserve";m=json.loads((q/"sources.json").read_text())
    f=q/"source.csv";raw=f.read_bytes()
    assert hashlib.sha256(raw).hexdigest()==m["sha256"]
    rows=list(csv.DictReader(raw.decode("utf-8-sig").splitlines()))
    assert len(rows)==38454
    times=[datetime.datetime.fromisoformat(r["utc_timestamp"].replace("Z","+00:00")) for r in rows]
    assert all((b-a).total_seconds()==3600 for a,b in zip(times,times[1:]))
    rng=np.random.default_rng(SEED)
    for site in m["import_columns"]:
        v=np.array([float(r[site]) if r[site] else np.nan for r in rows])
        bad=np.array([site in r.get("interpolated","") for r in rows])
        v=np.diff(v);v[bad[:-1]|bad[1:]]=np.nan
        ok=np.isfinite(v)&(v>=0);z=np.r_[0,np.cumsum(~ok)]
        for n in (24,168,720):
            starts=np.flatnonzero(z[n:]==z[:-n])
            assert len(starts)>1
            a=int(rng.choice(starts));choices=starts[(starts+n<=a)|(starts>=a+n)]
            assert len(choices)>0
            b=int(rng.choice(choices))
            for t in (a,b):
                l=v[t:t+n].copy()
                for C,P in ((2.,1.),(10.,3.)):
                    yield site,t,times[t].isoformat(),l,C,P

def main():
    rng=np.random.default_rng(SEED+1);records=[];arrays={}
    for i,(site,t,date,l,C,P) in enumerate(load()):
        funcs={"prefix":lambda:bisect(l,C,P,True),"scalar":lambda:bisect(l,C,P,False),"highs":lambda:lp(l,C,P)}
        # Warm each solver; check every timed output separately.
        for fn in funcs.values():check(l,C,P,fn())
        timing={k:[] for k in NAMES};sol={}
        for _ in range(3):
            for k in rng.permutation(NAMES):
                st=time.perf_counter_ns();z=funcs[k]();ms=(time.perf_counter_ns()-st)/1e6
                check(l,C,P,z);timing[k].append(ms);sol[k]=z
        p=sol["prefix"][0];ref=sol["highs"][0];s=sol["scalar"][0]
        tol=2e-6*max(1.,float(l.max()))
        assert abs(p-ref)<=tol and abs(s-ref)<=tol,(p,s,ref,tol)
        med={k:float(np.median(v)) for k,v in timing.items()}
        fastest=min(("scalar","highs"),key=med.get)
        row={"case":i,"site":site,"start":t,"utc":date,"hours":len(l),"capacity_kwh":C,"power_kw":P,"uncontrolled_kw":float(l.max()),"peaks_kw":{k:float(z[0]) for k,z in sol.items()},"objective_abs_error":abs(p-ref),"max_constraint_residual":max(check(l,C,P,z)[v] for z in sol.values() for v in ("balance","power","soc","grid")),"timings_ms":timing,"median_ms":med,"fastest_baseline":fastest,"speed_ratio":med[fastest]/med["prefix"]}
        records.append(row)
        arrays[f"load_{i}"]=l
        for k,z in sol.items():arrays[f"{k}_{i}"]=np.stack(z[1:])
        if (i+1)%12==0:print("Cases verified:",i+1,flush=True)
    assert len(records)==72
    summaries={}
    for n in (24,168,720):
        rr=[r for r in records if r["hours"]==n];v=np.array([r["speed_ratio"] for r in rr])
        summaries[str(n)]={"cases":len(rr),"median_ratio":float(np.median(v)),"minimum_ratio":float(v.min()),"max_objective_error_kw":max(r["objective_abs_error"] for r in rr)}
    long=[r["speed_ratio"] for r in records if r["hours"]>=168]
    ratio=float(np.median(long));minimum=float(min(long))
    r={"seed":SEED,"numpy":np.__version__,"scipy":scipy.__version__,"cases":len(records),"timed_solves":len(records)*9,"schedule_hour_checks":sum(x["hours"]*9 for x in records),"max_objective_error_kw":max(x["objective_abs_error"] for x in records),"max_constraint_residual":max(x["max_constraint_residual"] for x in records),"summaries":summaries,"long_median_ratio":ratio,"long_minimum_ratio":minimum,"gate_pass":ratio>=2 and minimum>=.8,"rows":records}
    np.savez_compressed(ROOT/"schedules.npz",**arrays)
    (ROOT/"results.json").open("x",encoding="utf-8").write(json.dumps(r,indent=2,allow_nan=False)+"\n")
    print(json.dumps({k:v for k,v in r.items() if k!="rows"},indent=2))
if __name__=="__main__":main()
