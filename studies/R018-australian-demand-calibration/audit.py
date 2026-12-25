"""Independent source parsing, causal calibration and result aggregation."""
import csv,hashlib,json,math,statistics,zipfile
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parent
meta=json.loads((ROOT/"sources.json").read_text())
raw=(ROOT/"source.zip").read_bytes()
assert hashlib.sha256(raw).hexdigest()==meta["sha256"]
assert hashlib.md5(raw).hexdigest()==meta["md5"]
r=json.loads((ROOT/"results.json").read_text())
a=np.load(ROOT/"envelopes.npz",allow_pickle=False)
methods=r["methods"];records=[];rolls={k:[] for k in methods}
checked=0;negative_counts={}
with zipfile.ZipFile(ROOT/"source.zip") as z:
    lines=z.read(meta["member"]).decode("cp1252").splitlines()
for line in lines[lines.index("@data")+1:]:
    if not line.strip():continue
    fields=line.split(":",3);state=fields[1]
    values=np.array([float(x) for x in fields[3].split(",")])
    n=len(values)//48;train=n//2;test=3*n//4
    d=values[:n*48].reshape(n,48)
    negative_counts[state]=int(np.sum(values<0))
    assert np.isfinite(values).all() and not np.any(d[train:]<0)
    norm=statistics.median(d[:train].ravel());assert norm>0
    d=d/norm
    assert np.array_equal(a[state+"_truth"],d[test:])
    assert np.array_equal(a[state+"_meta"],[len(values),n,train,test,norm])
    point=np.zeros_like(d)
    point[28:]=np.median(np.stack([d[28-lag:n-lag] for lag in (7,14,21,28)]),axis=0)
    assert np.array_equal(a[state+"_point"],point[test:])
    e=np.abs(d-point)
    fixed=np.array([max(.01,statistics.fmean(e[28:train,h])) for h in range(48)])
    # Independently use rolling prefix sums, not the experiment's window means.
    cs=np.vstack([np.zeros((1,48)),np.cumsum(e,axis=0)])
    dyn=np.ones_like(d)
    dyn[56:]=np.maximum(.01,(cs[56:n]-cs[28:n-28])/28)
    scales=(np.ones_like(d),np.broadcast_to(fixed,d.shape),dyn)
    score=np.array([np.maximum(0,np.max((d-point)/s,axis=1)) for s in scales])
    for j,name in enumerate(methods):
        k=0 if j==0 else (j-1)%3;alpha=.1
        up=a[state+"_upper"][j]
        for idx,t in enumerate(range(test,n)):
            start,stop=(train,test) if j==0 else (max(train,t-90),t)
            seq=sorted(score[k,start:stop].tolist())
            rank=min(len(seq),max(1,math.ceil((len(seq)+1)*(1-alpha))))
            q=seq[rank-1]
            assert abs(q-a[state+"_q"][j,idx])<1e-8
            assert abs(alpha-a[state+"_alpha"][j,idx])<1e-12
            expected=point[t]+q*scales[k][t]
            assert np.allclose(expected,up[idx],atol=1e-9,rtol=1e-10)
            if j>=4:
                miss=bool(np.any(d[t]>up[idx]+1e-12))
                alpha=min(.3,max(.01,alpha+.02*(.1-int(miss))))
            checked+=48
        mask=d[test:]>up+1e-12
        covered=~mask.any(axis=1)
        c=np.r_[0,np.cumsum(covered,dtype=np.int64)]
        rolling=(c[90:]-c[:-90])/90
        s={"state":state,"method":name,"days":n-test,"joint_coverage":statistics.fmean(covered),"hourly_coverage":float((~mask).mean()),"rolling_p10":float(np.quantile(rolling,.1)),"margin":float((up-point[test:]).mean()),"positive_exceedance":float(np.maximum(d[test:]-up,0).mean()),"mean_upper":float(up.mean())}
        orig=next(x for x in r["state_metrics"] if x["state"]==state and x["method"]==name)
        assert all(abs(s[k]-orig[k])<1e-12 for k in s if k not in ("state","method"))
        records.append(s);rolls[name].extend(rolling.tolist())
assert negative_counts=={"NSW":0,"VIC":0,"QUN":0,"SA":0,"TAS":22}
assert checked==r["half_hour_checks"]
for name in methods:
    rr=[x for x in records if x["method"]==name];n=sum(x["days"] for x in rr)
    s=r["summary"][name]
    for key in ("joint_coverage","hourly_coverage","margin","positive_exceedance","mean_upper"):
        assert abs(statistics.fsum(x["days"]*x[key] for x in rr)/n-s[key])<1e-12
    worst=min(x["joint_coverage"] for x in rr);p10=float(np.quantile(rolls[name],.1))
    assert abs(worst-s["worst_state"])<1e-12 and abs(p10-s["rolling_p10"])<1e-12
    assert s["eligible"]==(s["joint_coverage"]>=.895 and worst>=.88 and p10>=.80)
best=min((k for k in methods[:-1] if r["summary"][k]["eligible"]),key=lambda k:r["summary"][k]["margin"])
reduction=1-r["summary"][methods[-1]]["margin"]/r["summary"][best]["margin"]
assert best==r["best_eligible_baseline"] and abs(reduction-r["margin_reduction"])<1e-12
assert r["gate_pass"]==(r["summary"][methods[-1]]["eligible"] and reduction>=.05)
out={"verified":True,"half_hour_envelopes_checked":checked,"method_day_checks":r["method_day_checks"],"negative_source_counts":negative_counts,"envelopes_sha256":hashlib.sha256((ROOT/"envelopes.npz").read_bytes()).hexdigest(),"scope":"independent parsing, lagged point reconstruction, prefix-sum dynamic scales, sorted score ranks, feedback states and metrics; not field validation or novelty proof"}
(ROOT/"audit.json").open("x",encoding="utf-8").write(json.dumps(out,indent=2)+"\n")
print(json.dumps(out))
