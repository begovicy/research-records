"""Independent source alignment, causal calibration and LP spot checks."""
import csv,datetime as dt,hashlib,json,math,statistics,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parent
dep=ROOT.parent/"R005-structural-solver-audit"/"_deps"
if dep.exists():sys.path.insert(0,str(dep))
from scipy.optimize import linprog
from scipy.sparse import coo_matrix
r=json.loads((ROOT/"results.json").read_text())
z=np.load(ROOT/"envelopes.npz",allow_pickle=False)
src=ROOT.parent/"R012-peak-reserve"
manifest=json.loads((src/"sources.json").read_text())
raw=(src/"source.csv").read_bytes()
assert hashlib.sha256(raw).hexdigest()==manifest["sha256"]
# Build independent complete-day records from adjacent cumulative readings.
source=list(csv.DictReader(raw.decode("utf-8-sig").splitlines()))
def source_days(site):
    daily={}
    for a,b in zip(source,source[1:]):
        if not a[site] or not b[site] or site in a.get("interpolated","") or site in b.get("interpolated",""):continue
        x=float(b[site])-float(a[site])
        if not math.isfinite(x) or x<0:continue
        t=dt.datetime.fromisoformat(a["utc_timestamp"].replace("Z","+00:00"))
        daily.setdefault(t.date().isoformat(),{})[t.hour]=x
    dates=sorted(k for k,v in daily.items() if len(v)==24)
    return dates,np.array([[daily[k][h] for h in range(24)] for k in dates])
def independent_lp(v):
    n=len(v);t=np.arange(n);o=np.ones(n);peak=3*n
    eq=coo_matrix((np.r_[-.95*o,o/.95,o,-o[1:]],(np.r_[t,t,t,t[1:]],np.r_[t,t+n,t+2*n,t[:-1]+2*n])),shape=(n,3*n+1)).tocsr()
    rhs=np.zeros(n);rhs[0]=1
    ub=coo_matrix((np.r_[o,-o,-o,-o,o],(np.r_[t,t,t,t+n,t+n],np.r_[t,t+n,np.full(n,peak),t,t+n])),shape=(2*n,3*n+1)).tocsr()
    obj=np.zeros(3*n+1);obj[-1]=1
    bounds=[(0,.8)]*n+[(0,1)]*n+[(0,2)]*(n-1)+[(1,2),(0,None)]
    x=linprog(obj,A_ub=ub,b_ub=np.r_[-v,v],A_eq=eq,b_eq=rhs,bounds=bounds,method="highs")
    assert x.success,x.message
    return float(x.fun)
def feasible(v,g):
    s=1.
    for x in v:
        d=max(x-g,0);c=min(.8,max(g-x,0))
        if d>1+1e-9:return False
        s=min(2.,s+.95*c-d/.95)
        if s<-1e-9:return False
    return s>=1-1e-9
def verify_cap(v,g):
    assert feasible(v,g)
    delta=2e-6*max(1,max(v))
    if g>delta:assert not feasible(v,g-delta)
    return delta
checked=lp_count=hours=0;gaps=[]
for site in r["sites"]:
    key=site["site"];dates,D=source_days(key)
    a=site["train"];b=a+site["calibration"]
    assert a==len(D)//2 and b==3*len(D)//4 and len(D)-b==site["test"]
    assert site["dates"]==[dates[0],dates[a],dates[b],dates[-1]]
    train=list(range(a))
    groups=[dt.date.fromisoformat(d).weekday()>=5 for d in dates]
    profiles={}
    for kind in (False,True):
        ix=[i for i in train if groups[i]==kind]
        if len(ix)<10:ix=train
        profiles[kind]=np.array([statistics.median(D[i,h] for i in ix) for h in range(24)])
    points=np.array([profiles[g] for g in groups])
    scale=np.array([max(.1,statistics.fmean(abs(D[i,h]-points[i,h]) for i in train)) for h in range(24)])
    def scores(i):return (max(D[i]),max(0.,max(D[i]-points[i])),max(0.,max((D[i]-points[i])/scale)))
    score=[scores(i) for i in range(len(D))]
    rr=[x for x in r["rows"] if x["site"]==key]
    assert len(rr)==(len(D)-b)*6
    for j,(row,pair) in enumerate(zip(rr,z[key])):
        t=b+j//6;k=j%6;kind=k%3
        assert row["method"]==r["methods"][k] and row["date"]==dates[t] and row["index"]==t
        true,upper=pair
        assert np.array_equal(D[t],true)
        begin,end=(a,b) if k<3 else (max(a,t-90),t)
        vals=sorted(score[i][kind] for i in range(begin,end))
        q=vals[min(len(vals),math.ceil(.9*(len(vals)+1)))-1]
        expected=np.full(24,q) if kind==0 else points[t]+q*(1 if kind==1 else scale)
        assert abs(q-row["q"])<1e-10 and np.allclose(expected,upper,rtol=0,atol=1e-10)
        assert row["covered_hours"]==sum(true<=upper+1e-10)
        assert row["covered"]==(row["covered_hours"]==24)
        g,oracle=row["cap_kw"],row["oracle_cap_kw"]
        verify_cap(upper,g);tol=verify_cap(true,oracle)
        assert row["adequate"]==(g+tol>=oracle) and row["forward_feasible"]==feasible(true,g)
        assert abs(row["positive_excess_kw"]-max(0,g-oracle))<1e-12
        assert abs(row["mean_upper_kw"]-statistics.fmean(upper))<1e-10
        if t==b:
            lp=independent_lp(upper);lp_count+=1;gaps.append(abs(lp-g))
            assert abs(lp-g)<=2e-6*max(1,max(upper))
            if k==0:
                lp=independent_lp(true);lp_count+=1;gaps.append(abs(lp-oracle))
                assert abs(lp-oracle)<=tol
        checked+=1;hours+=24
assert checked==r["evaluations"] and hours==r["hourly_comparisons"] and lp_count==42
for name,s in r["summary"].items():
    rr=[x for x in r["rows"] if x["method"]==name]
    n=len(rr)
    assert abs(s["joint_coverage"]-sum(x["covered"] for x in rr)/n)<1e-12
    assert abs(s["cap_adequacy"]-sum(x["adequate"] for x in rr)/n)<1e-12
    assert abs(s["actual_forward_feasible"]-sum(x["forward_feasible"] for x in rr)/n)<1e-12
    assert abs(s["mean_positive_cap_excess_kw"]-statistics.fmean(x["positive_excess_kw"] for x in rr))<1e-12
    worst=min(statistics.fmean(x["covered"] for x in rr if x["site"]==site["site"]) for site in r["sites"])
    assert abs(worst-s["worst_site_coverage"])<1e-12
    assert s["eligible"]==(s["joint_coverage"]>=.9 and worst>=.85 and s["cap_adequacy"]>=.95)
assert not any(s["eligible"] for s in r["summary"].values()) and not r["gate_pass"]
out={"verified":True,"source_days_checked":sum(x["test"] for x in r["sites"]),"envelopes_checked":checked,"hourly_comparisons":hours,"independent_lp_count":lp_count,"max_lp_gap_kw":max(gaps),"envelopes_sha256":hashlib.sha256((ROOT/"envelopes.npz").read_bytes()).hexdigest(),"scope":"Independent complete-day source alignment, causal quantile reconstruction, all cap feasibility and lower-cap checks, independent LP spot checks and gate; not a field validation."}
(ROOT/"audit.json").open("x",encoding="utf-8").write(json.dumps(out,indent=2)+"\n")
print(json.dumps(out))
