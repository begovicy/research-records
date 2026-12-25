"""Check source alignment and aggregate metrics independently from saved predictions."""
import csv,hashlib,json
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parent
s=ROOT.parent/"R011-delayed-thermal-forecast"
r=json.loads((ROOT/"results.json").read_text())
m={x["name"]:x for x in json.loads((s/"sources.json").read_text())}
z=np.load(ROOT/"predictions.npz",allow_pickle=False)
total=0;gates=[]
for c in r["cases"]:
    name,h=c["site"],c["horizon"];key=name+"_"+str(h)
    raw=(s/"data"/(name+".csv")).read_bytes()
    assert hashlib.sha256(raw).hexdigest()==m[name]["sha256"]
    vals=np.array([float(x["OT"]) for x in csv.DictReader(raw.decode().splitlines())])
    t=np.arange(11520,len(vals)-h)
    y=vals[t+h]-vals[t]
    assert np.array_equal(z[key+"_origins"],t)
    assert np.array_equal(z[key+"_target_delta"],y)
    p=z[key+"_prediction_delta"]
    assert p.shape==(len(r["methods"]),64,len(t)) and np.isfinite(p).all()
    counts=np.array([i.bit_count() for i in range(64)])
    err=np.abs(p-y[None,None,:])
    for j,method in enumerate(r["methods"]):
        a=c["stats"][method]
        assert abs(np.sum(err[j,1:])/(63*len(t))-a["missing_mae"])<1e-11
        assert abs(np.sum(err[j,0])/len(t)-a["clean_mae"])<1e-11
        assert abs(np.quantile(err[j,1:],.9)-a["missing_p90"])<1e-11
        for k in range(7):assert abs(err[j,counts==k].mean()-a["by_count"][k])<1e-11
    assert np.all(p[0]==0)
    assert np.all(p[1]==p[1,:1])
    st=c["stats"];b=min(r["methods"][:-2],key=lambda n:st[n]["missing_mae"])
    assert b==c["best_nonbank"]
    red=1-st["affine"]["missing_mae"]/st[b]["missing_mae"]
    bank=st["affine"]["missing_mae"]/st["bank"]["missing_mae"]
    clean=st["affine"]["clean_mae"]/st["full_zero"]["clean_mae"]
    assert abs(red-c["reduction"])<1e-12 and abs(bank-c["bank_ratio"])<1e-12 and abs(clean-c["clean_ratio"])<1e-12
    assert st["affine"]["coefficients"]==427 and st["bank"]["coefficients"]==2368
    gates.append((red,bank,clean))
    total+=p.size
assert total==r["forecast_checks"]
gate=sum(x[0]>=.05 for x in gates)>=3 and all(x[1]<=1.02 and x[2]<=1.02 for x in gates)
assert gate==r["gate_pass"]
a={"verified":True,"predictions_checked":total,"case_count":len(gates),"gate_pass":gate,"scope":"Independent source hashes, chronological target alignment, all saved prediction metrics, counts and advancement gate; not independent training reimplementation.","predictions_sha256":hashlib.sha256((ROOT/"predictions.npz").read_bytes()).hexdigest()}
(ROOT/"audit.json").write_text(json.dumps(a,indent=2)+"\n")
print(json.dumps(a))
