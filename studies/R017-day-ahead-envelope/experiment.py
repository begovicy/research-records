"""R017 chronological demand envelope comparison."""
import csv,datetime as dt,hashlib,importlib.util,json,math,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parent
SITES=ROOT.parent/"R012-peak-reserve"
sys.path.insert(0,str(ROOT.parent/"R016-robust-storage-reserve"))
from reserve import plan,replay
NAMES=("fixed_peak","fixed_additive","fixed_scaled","rolling_peak","rolling_additive","rolling_scaled")
def load():
    m=json.loads((SITES/"sources.json").read_text())
    raw=(SITES/"source.csv").read_bytes()
    assert hashlib.sha256(raw).hexdigest()==m["sha256"]
    rows=list(csv.DictReader(raw.decode("utf-8-sig").splitlines()))
    assert len(rows)==m["rows"]
    times=[dt.datetime.fromisoformat(r["utc_timestamp"].replace("Z","+00:00")) for r in rows]
    assert all((b-a).total_seconds()==3600 for a,b in zip(times,times[1:]))
    for site in m["import_columns"]:
        v=np.array([float(r[site]) if r[site] else np.nan for r in rows])
        bad=np.array([site in r.get("interpolated","") for r in rows])
        v=np.diff(v);v[bad[:-1]|bad[1:]]=np.nan
        dates=[];d=[]
        for i,t in enumerate(times[:-24]):
            if t.hour!=0:continue
            x=v[i:i+24]
            if len(x)==24 and np.isfinite(x).all() and min(x)>=0:
                dates.append(t.date().isoformat());d.append(x)
        yield site,np.array(d),dates
def q90(s):
    return float(np.sort(s)[min(len(s),math.ceil(.90*(len(s)+1)))-1])
def cap(v):
    return plan(v,2,.8,1,1,1)
def forward_feasible(v,g):
    s=1.
    for x in v:
        if x-g>1+1e-9:return False
        s=min(2.,s+.95*min(.8,max(g-x,0))-max(x-g,0)/.95)
        if s<-1e-9:return False
    return s>=1-1e-9
def summarize(rows):
    n=len(rows)
    return {"days":n,"joint_coverage":sum(r["covered"] for r in rows)/n,
            "hour_coverage":sum(r["covered_hours"] for r in rows)/(24*n),
            "cap_adequacy":sum(r["adequate"] for r in rows)/n,
            "actual_forward_feasible":sum(r["forward_feasible"] for r in rows)/n,
            "mean_upper_kw":float(np.mean([r["mean_upper_kw"] for r in rows])),
            "mean_positive_cap_excess_kw":float(np.mean([r["positive_excess_kw"] for r in rows])),
            "mean_cap_kw":float(np.mean([r["cap_kw"] for r in rows])),
            "covered_replays":sum(r["covered"] for r in rows)}
def run_site(site,D,dates):
    n=len(D);a=n//2;b=3*n//4
    group=np.array([dt.date.fromisoformat(d).weekday()>=5 for d in dates])
    base=np.median(D[:a],axis=0)
    profiles=np.stack([np.median(D[:a][group[:a]==v],axis=0) if sum(group[:a]==v)>=10 else base for v in (False,True)])
    point=profiles[group.astype(int)]
    scale=np.maximum(.1,np.mean(abs(D[:a]-point[:a]),axis=0))
    scores=np.column_stack((np.max(D,axis=1),np.maximum(0,np.max(D-point,axis=1)),np.maximum(0,np.max((D-point)/scale,axis=1))))
    rows=[];arr=[]
    fixed=[q90(scores[a:b,k]) for k in range(3)]
    for t in range(b,n):
        true=D[t];oracle=cap(true)["cap_kw"]
        for j,name in enumerate(NAMES):
            k=j%3
            q=fixed[k] if j<3 else q90(scores[max(a,t-90):t,k])
            u=np.full(24,q) if k==0 else point[t]+q*(1 if k==1 else scale)
            pl=cap(u);g=pl["cap_kw"]
            # independent maximum-SOC recurrence, every envelope
            assert forward_feasible(u,g),(site,t,name,g)
            covered=bool(np.all(true<=u+1e-10));adequate=bool(g+2e-6*max(1,max(true))>=oracle)
            feasible=forward_feasible(true,g)
            # If covered, policy must work. Outside envelope, no R016 success is claimed.
            if covered:
                z=replay(pl,true)
                c,d,s,grid=(np.array(z[k]) for k in ("charge_kw","discharge_kw","soc_kwh","grid_kw"))
                assert max(abs(s-(1+np.cumsum(.95*c-d/.95))))<1e-8
                assert min(s)>=-1e-8 and max(s)<=2+1e-8 and s[-1]>=1-1e-8
                assert min(grid)>=-1e-8 and max(grid)<=g+1e-8 and max(c)<=.8+1e-8 and max(d)<=1+1e-8
                assert np.all(c*d==0)
                assert adequate and feasible
            rows.append({"site":site,"date":dates[t],"index":t,"method":name,"covered":covered,
                         "covered_hours":int(sum(true<=u+1e-10)),"cap_kw":g,"oracle_cap_kw":oracle,
                         "positive_excess_kw":max(0.,g-oracle),"adequate":adequate,"forward_feasible":bool(feasible),
                         "mean_upper_kw":float(np.mean(u)),"q":q})
            arr.append(np.stack([true,u]))
    return rows,np.stack(arr),{"site":site,"train":a,"calibration":b-a,"test":n-b,"dates":[dates[0],dates[a],dates[b],dates[-1]]}
def main():
    rows=[];arrays={};sites=[]
    for site,D,dates in load():
        if len(D)<180:print("Ineligible",site,len(D),flush=True);continue
        r,z,s=run_site(site,D,dates);rows.extend(r);arrays[site]=z;sites.append(s)
        print(site,s["test"],"test days",flush=True)
    assert len(sites)==6
    summary={}
    for name in NAMES:
        rr=[r for r in rows if r["method"]==name]
        s=summarize(rr)
        s["sites"]={site["site"]:summarize([r for r in rr if r["site"]==site["site"]]) for site in sites}
        s["worst_site_coverage"]=min(x["joint_coverage"] for x in s["sites"].values())
        s["eligible"]=bool(s["joint_coverage"]>=.9 and s["worst_site_coverage"]>=.85 and s["cap_adequacy"]>=.95)
        summary[name]=s
    eligible=[k for k in NAMES[:-1] if summary[k]["eligible"]]
    best=min(eligible,key=lambda k:summary[k]["mean_positive_cap_excess_kw"]) if eligible else None
    reduction=1-summary[NAMES[-1]]["mean_positive_cap_excess_kw"]/summary[best]["mean_positive_cap_excess_kw"] if best and summary[best]["mean_positive_cap_excess_kw"]>0 else None
    out={"sites":sites,"methods":list(NAMES),"test_days":sum(x["test"] for x in sites),
         "evaluations":len(rows),"hourly_comparisons":len(rows)*24,"summary":summary,"best_eligible_baseline":best,
         "reduction":reduction,"gate_pass":bool(summary[NAMES[-1]]["eligible"] and reduction is not None and reduction>=.05),
         "rows":rows}
    np.savez_compressed(ROOT/"envelopes.npz",**arrays)
    (ROOT/"results.json").open("x",encoding="utf-8").write(json.dumps(out,indent=2,allow_nan=False)+"\n")
    print(json.dumps({k:v for k,v in out.items() if k not in ("summary","rows")}),flush=True)
    for k,s in summary.items():print(k,"coverage",s["joint_coverage"],"worst",s["worst_site_coverage"],"adequacy",s["cap_adequacy"],"excess",s["mean_positive_cap_excess_kw"],"eligible",s["eligible"],flush=True)
if __name__=="__main__":main()
