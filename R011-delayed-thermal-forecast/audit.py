"""Recompute holdout metrics against the independently read source target column."""
import csv,hashlib,io,json
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parent
r=json.loads((ROOT/"results.json").read_text())
sources=json.loads((ROOT/"sources.json").read_text())
z=np.load(ROOT/"predictions.npz",allow_pickle=False)
checked=0
for s in sources:
    data=(ROOT/"data"/(s["name"]+".csv")).read_bytes()
    assert hashlib.sha256(data).hexdigest()==s["sha256"]
    actual=np.array([float(x["OT"]) for x in csv.DictReader(io.StringIO(data.decode("utf-8")))])
    for row in [v for v in r["rows"] if v["site"]==s["name"]]:
        h=row["horizon"];key=f'{s["name"]}_{h}'
        t,y,p=(z[key+"_"+k] for k in ("origins","target","predictions"))
        assert np.array_equal(t,np.arange(11520,len(actual)-h))
        assert np.array_equal(y,actual[t+h]) and p.shape==(len(t),len(r["methods"]))
        assert np.array_equal(p[:,0],actual[t]) and np.array_equal(p[:,1],actual[t+h-24])
        assert np.isfinite(p).all()
        for j,m in enumerate(r["methods"]):
            d=p[:,j]-actual[t+h];errors=np.sort(np.abs(d));n=len(d)
            q=.9*(n-1);lo=int(q);f=q-lo
            vals={"mae":float(errors.sum()/n),"rmse":float(np.sqrt(np.dot(d,d)/n)),"p90":float((1-f)*errors[lo]+f*errors[lo+1])}
            for k,v in vals.items():assert abs(v-row["stats"][m][k])<1e-10
            checked+=n
        best=min(r["methods"][:-1],key=lambda m:row["stats"][m]["mae"])
        assert best==row["best_baseline"]
        assert abs(1-row["stats"]["shrink"]["mae"]/row["stats"][best]["mae"]-row["mae_reduction"])<1e-12
assert checked==r["forecast_origins"]*len(r["methods"])
assert not r["gate_pass"]
out={"verified":True,"forecast_origins":r["forecast_origins"],"predictions_checked":checked,"scope":"independent source target alignment, baseline persistence/seasonal predictions and error aggregation; not independent implementation of online ridge or shrinkage","predictions_sha256":hashlib.sha256((ROOT/"predictions.npz").read_bytes()).hexdigest()}
(ROOT/"audit.json").write_text(json.dumps(out,indent=2)+"\n",encoding="utf-8")
print(json.dumps(out))
