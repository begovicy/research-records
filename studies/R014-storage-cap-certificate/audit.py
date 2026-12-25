"""Independent source alignment, scalar recurrence, schedule and metric audit."""
import csv,json,hashlib,datetime,math
from pathlib import Path
import numpy as np
R=Path(__file__).resolve().parent
d=R.parent/"R012-peak-reserve";m=json.loads((d/"sources.json").read_text())
raw=(d/"source.csv").read_bytes();assert hashlib.sha256(raw).hexdigest()==m["sha256"]
source=list(csv.DictReader(raw.decode("utf-8-sig").splitlines()))
r=json.loads((R/"results.json").read_text())
assert r["cases"]==len(r["rows"])==72
z=np.load(R/"schedules.npz",allow_pickle=False)
rng=np.random.default_rng(r["seed"])
expected=[]
for site in m["import_columns"]:
    values=np.array([float(x[site]) if x[site] else np.nan for x in source])
    invalid=[site in x.get("interpolated","") for x in source]
    diff=np.diff(values)
    ok=np.isfinite(diff)&(diff>=0)&~np.asarray(invalid[:-1])&~np.asarray(invalid[1:])
    for n in (24,168,720):
        # Independent candidate-window selection via convolution.
        starts=np.flatnonzero(np.convolve(ok.astype(np.int64),np.ones(n,np.int64),mode="valid")==n)
        a=int(rng.choice(starts));b=int(rng.choice(starts[(starts+n<=a)|(starts>=a+n)]))
        for t in (a,b):
            for C,P in ((2.,1.),(10.,3.)):expected.append((site,t,n,C,P,diff[t:t+n]))
checks=0;maxres=0.;maxerr=0.;ratios=[]
for row,ex in zip(r["rows"],expected):
    site,t,n,C,P,l=ex;i=row["case"];assert i==checks
    assert (row["site"],row["start"],row["hours"],row["capacity_kwh"],row["power_kw"])==(site,t,n,C,P)
    assert datetime.datetime.fromisoformat(row["utc"])==datetime.datetime.fromisoformat(source[t]["utc_timestamp"].replace("Z","+00:00"))
    assert np.array_equal(l,z[f"load_{i}"])
    peak=float(max(l));assert abs(peak-row["uncontrolled_kw"])<1e-12
    # Independent maximum-SOC recurrence for chosen cap and a cap below the LP optimum.
    def attainable(cap):
        s=C/2
        for load in l:
            if load>cap:
                delta=float(load-cap)
                if delta>P+1e-10:return False
                s-=delta/.95
            else:s=min(C,s+.95*min(P,float(cap-load)))
            if s< -1e-9:return False
        return s>=C/2-1e-9
    ref=row["peaks_kw"]["highs"]
    assert attainable(row["peaks_kw"]["prefix"])
    margin=2e-6*max(1.,peak)
    if ref>margin:assert not attainable(ref-margin)
    for k in ("prefix","scalar","highs"):
        c,d,s=z[f"{k}_{i}"];assert c.shape==d.shape==s.shape==(n,)
        grid=l+c-d;energy=np.r_[C/2,s[:-1]]+.95*c-d/.95
        res=max(float(np.max(abs(energy-s))),float(np.max(c-P)),float(np.max(d-P)),float(np.max(-c)),float(np.max(-d)),float(np.max(s-C)),float(np.max(-s)),float(C/2-s[-1]),float(np.max(grid-row["peaks_kw"][k])),float(np.max(-grid)),0.)
        assert res<=5e-7*max(1.,C,P,peak)
        maxres=max(maxres,res)
        if k!="highs":assert np.max(np.minimum(c,d))<=1e-10
        assert len(row["timings_ms"][k])==3 and all(math.isfinite(v) and v>0 for v in row["timings_ms"][k])
        med=float(np.median(row["timings_ms"][k]))
        assert abs(med-row["median_ms"][k])<1e-12
    err=abs(row["peaks_kw"]["prefix"]-ref);assert err<=margin
    assert abs(row["peaks_kw"]["scalar"]-ref)<=margin
    assert abs(err-row["objective_abs_error"])<1e-12;maxerr=max(maxerr,err)
    ratio=min(row["median_ms"]["scalar"],row["median_ms"]["highs"])/row["median_ms"]["prefix"]
    assert abs(ratio-row["speed_ratio"])<1e-12
    if n>=168:ratios.append(ratio)
    checks+=1
assert abs(maxerr-r["max_objective_error_kw"])<1e-12
assert len(ratios)==48
med=float(np.median(ratios));mi=float(min(ratios))
assert med==r["long_median_ratio"] and mi==r["long_minimum_ratio"]
assert bool(med>=2 and mi>=.8)==r["gate_pass"]
a={"verified":True,"cases":checks,"saved_schedules":checks*3,"saved_schedule_hours":sum(x["hours"]*3 for x in r["rows"]),"timing_records":checks*9,"max_objective_error_kw":maxerr,"max_independent_schedule_residual":maxres,"long_median_ratio":med,"gate_pass":r["gate_pass"],"source_sha256":m["sha256"],"schedules_sha256":hashlib.sha256((R/"schedules.npz").read_bytes()).hexdigest(),"scope":"Source and seeded window alignment, saved schedule constraints, below-optimum cap infeasibility check via separate scalar recurrence, timing/decision aggregation; not independent timing rerun."}
(R/"audit.json").open("x",encoding="utf-8").write(json.dumps(a,indent=2)+"\n")
print(json.dumps(a,indent=2))
