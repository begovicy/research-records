"""Independent source-day reconstruction and bisection check of offline lower bound."""
import csv, json, datetime as dt, hashlib
from collections import defaultdict
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parent
r=json.loads((ROOT/"results.json").read_text());s=json.loads((ROOT/"sources.json").read_text())
assert hashlib.sha256((ROOT/"source.csv").read_bytes()).hexdigest()==s["sha256"]
v=np.load(ROOT/"trajectories.npz",allow_pickle=False)["values"]
assert v.shape==(r["records"],3,24) and np.isfinite(v).all()
days=defaultdict(dict)
rows=list(csv.DictReader((ROOT/"source.csv").open(encoding="utf-8-sig")))
for a,b in zip(rows,rows[1:]):
    time=dt.datetime.strptime(a["utc_timestamp"],"%Y-%m-%dT%H:%M:%SZ")
    end=dt.datetime.strptime(b["utc_timestamp"],"%Y-%m-%dT%H:%M:%SZ")
    assert end-time==dt.timedelta(hours=1)
    key=time.date().isoformat()
    for col in s["import_columns"]:
        if not a[col] or not b[col] or col in a.get("interpolated","") or col in b.get("interpolated",""):continue
        delta=float(b[col])-float(a[col])
        if np.isfinite(delta) and delta>=0:
            days[(col,key)][time.hour]=delta
site={x["site"]:x for x in r["sites"]}
seen=defaultdict(set);oracle_count=0;max_oracle_error=0.
for j,row in enumerate(r["rows"]):
    key=(row["site"],row["day"]);method=row["method"]
    assert method not in seen[key];seen[key].add(method)
    source=days[key]
    assert len(source)==24
    load,residual,action=v[j]
    assert np.array_equal(load,[source[t] for t in range(24)])
    p=site[key[0]]["power_kw"];e=site[key[0]]["energy_kwh"]
    assert np.all(action>=0) and np.max(action)<=p+1e-9 and np.sum(action)<=e+1e-9
    assert np.all(residual>=-1e-9) and np.max(np.abs(residual+action-load))<1e-9
    assert abs(row["peak"]-max(residual))<1e-9 and abs(row["energy"]-sum(action))<1e-9
    lo=0.;hi=max(load)
    for _ in range(50):
        t=(lo+hi)*.5
        need=np.maximum(load-t,0.)
        if max(need)<=p and sum(need)<=e:hi=t
        else:lo=t
    assert max(residual)>=hi-1e-8
    if method=="oracle":
        max_oracle_error=max(max_oracle_error,abs(max(residual)-hi));oracle_count+=1
        assert abs(max(residual)-hi)<1e-8
assert oracle_count==r["days"] and len(seen)==r["days"]
assert all(a=={"none","fixed","point","median","reserve","oracle"} for a in seen.values())
for c,sx in site.items():
    eligible=sorted(day for (col,day),slots in days.items() if col==c and len(slots)==24)
    assert len(eligible)==sx["eligible_days"]
    assert sorted(d for (col,d) in seen if col==c)==eligible[sx["train_days"]:]
    for m,st in sx["stats"].items():
        a=[z for z in r["rows"] if z["site"]==c and z["method"]==m]
        assert len(a)==sx["test_days"]
        assert abs(np.mean([z["peak"] for z in a])-st["mean_peak"])<1e-12
        assert abs(np.quantile([z["peak"] for z in a],.95)-st["p95_peak"])<1e-12
        assert abs(np.mean([z["energy"] for z in a])-st["mean_energy"])<1e-12
assert r["gate_pass"]== (sum(x["reduction"]>=.05 for x in r["sites"])>=4 and all(x["reduction"]>=-.02 for x in r["sites"]))
out={"verified":True,"hourly_trajectory_checks":len(v)*24,"daily_policy_records":len(v),"offline_bisection_checks":oracle_count,"max_offline_error_kw":max_oracle_error,"scope":"independent source row eligibility, alignment, physical constraints, bisection lower bound and summary metrics; not independent implementation of causal controller","trajectory_sha256":hashlib.sha256((ROOT/"trajectories.npz").read_bytes()).hexdigest()}
(ROOT/"audit.json").write_text(json.dumps(out,indent=2)+"\n")
print(json.dumps(out))
