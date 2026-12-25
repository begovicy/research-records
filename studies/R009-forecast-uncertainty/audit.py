"""Independently check saved targets, strata, row alignment and interval metrics."""
import csv,hashlib,io,json,zipfile
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parent
r=json.loads((ROOT/"results.json").read_text())
f=ROOT.parent/"R002-episodic-monitoring/source.zip"
if not f.exists():f=ROOT.parent/"R002/source.zip"
assert hashlib.sha256(f.read_bytes()).hexdigest()==r["source_sha256"]
z=np.load(ROOT/"intervals.npz",allow_pickle=False)
site,t,g,season,y,b=(z[x] for x in ("site","t","regime","season","target","bounds"))
assert len(y)==r["predictions"] and b.shape==(len(y),7,2)
assert np.all(np.isfinite(b)) and np.all(b[:,:,0]>=0) and np.all(b[:,:,1]>=b[:,:,0])
with zipfile.ZipFile(f) as arc:
    for i,name in enumerate(sorted(n for n in arc.namelist() if n.endswith(".csv"))):
        rows=list(csv.DictReader(io.StringIO(arc.read(name).decode("utf-8"))))
        assert rows[0]["station"]==r["sites"][i]
        raw=np.array([float(row["PM2.5"]) if row["PM2.5"]!="NA" else np.nan for row in rows])
        ids=np.arange(17520,len(raw))
        ids=ids[np.isfinite(raw[ids])&np.isfinite(raw[ids-1])]
        m=site==i
        assert np.array_equal(t[m],ids) and np.array_equal(y[m],raw[ids])
        cut=np.quantile(raw[:8760][np.isfinite(raw[:8760])],[1/3,2/3])
        assert np.array_equal(g[m],np.searchsorted(cut,raw[ids-1],side="right"))
        assert np.array_equal(season[m],[int(rows[j]["month"])%12//3 for j in ids])
methods=("fixed","rolling_raw","rolling_norm","rolling_group","aci_station","aci_group","shrink_aci")
assert tuple(r["stats"])==methods
group=site*12+season*3+g
groups=[h for h in np.unique(group) if np.count_nonzero(group==h)>=100]
assert len(groups)==r["evaluated_groups"]
rows=[]
for j,m in enumerate(methods):
    lo,hi=b[:,j,0],b[:,j,1]
    missed=(y<lo)|(y>hi)
    dist=np.where(y<lo,lo-y,np.where(y>hi,y-hi,0))
    cov=1-np.count_nonzero(missed)/len(y)
    vals=np.array([1-np.count_nonzero(missed[group==h])/np.count_nonzero(group==h) for h in groups])
    score=float(np.sum(hi-lo+20*dist)/len(y))
    stat=r["stats"][m]
    assert abs(cov-stat["coverage"])<1e-12 and abs(score-stat["mean_score"])<1e-10
    assert abs(np.quantile(vals,.1)-stat["group_p10"])<1e-12 and abs(vals.min()-stat["group_min"])<1e-12
    rows.append({"method":m,"coverage":cov,"group_min":float(vals.min()),"score":score})
eligible=[m for m in methods[:-1] if r["stats"][m]["coverage"]>=.89 and r["stats"][m]["group_p10"]>=.85]
best=min(eligible,key=lambda m:r["stats"][m]["mean_score"])
assert best==r["best_eligible_baseline"] and not r["gate_pass"]
out={"verified":True,"rows_checked":len(y),"intervals_checked":b.shape[0]*b.shape[1],"groups":len(groups),"scope":"independent target alignment, missing-pair eligibility, regime/season reconstruction and metric recomputation; not independent recreation of online algorithm","interval_file_sha256":hashlib.sha256((ROOT/"intervals.npz").read_bytes()).hexdigest(),"methods":rows}
(ROOT/"audit.json").write_text(json.dumps(out,indent=2)+"\n",encoding="utf-8")
print(json.dumps({k:v for k,v in out.items() if k!="methods"}))
