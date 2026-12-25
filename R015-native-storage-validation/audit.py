"""Independent archived schedule and source-window audit."""
import datetime,hashlib,json,statistics,zipfile
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parent
r=json.loads((ROOT/"results.json").read_text())
m=json.loads((ROOT/"sources.json").read_text())
assert hashlib.sha256((ROOT/"source.zip").read_bytes()).hexdigest()==m["sha256"]
z=np.load(ROOT/"schedules.npz",allow_pickle=False)
eta=.95;rows=r["rows"];checked=0;hours=0
# Independently recover selected hour values from minute-index ranges.
wanted=set()
for a in rows:wanted.update(range(a["start_hour"],a["start_hour"]+a["hours"]))
samples={i:[] for i in wanted}
with zipfile.ZipFile(ROOT/"source.zip") as arc,arc.open(m["member"]) as f:
    f.readline()
    first=f.readline().decode().split(";")
    origin=datetime.datetime.strptime(first[0]+" "+first[1],"%d/%m/%Y %H:%M:%S")
    offset=origin.minute
    def append(i,raw):
        h=(i+offset)//60
        if h in samples:
            val=raw.split(b";")[2]
            samples[h].append(float(val))
    if 0 in samples:samples[0].append(float(first[2]))
    for i,line in enumerate(f,1):append(i,line)
    assert i+1==2075259
for a in rows:
    i=a["case"];n=a["hours"];C=a["capacity_kwh"];P=a["power_kw"];g0=a["start_hour"]
    l=z[f"load_{i}"];assert len(l)==n
    assert all(len(samples[j])==60 for j in range(g0,g0+n))
    expected=np.array([statistics.fmean(samples[j]) for j in range(g0,g0+n)])
    assert np.allclose(expected,l,atol=1e-12,rtol=0)
    assert datetime.datetime.fromisoformat(a["date"])==origin.replace(minute=0,second=0)+datetime.timedelta(hours=g0)
    for k in ("prefix","native","highs"):
        c,d,s=z[f"{k}_{i}"];g=a["peaks_kw"][k];grid=l+c-d
        reconstructed=C/2+np.cumsum(eta*c-d/eta)
        tol=5e-7*max(1,C,P,max(l))
        assert np.max(abs(reconstructed-s))<=tol
        assert min(c.min(),d.min(),s.min(),grid.min())>=-tol
        assert max(c.max(),d.max())<=P+tol and s.max()<=C+tol
        assert s[-1]>=C/2-tol and grid.max()<=g+tol
        assert abs(g-a["peaks_kw"]["highs"])<=2e-6*max(1,max(l))
        checked+=1;hours+=n
    med={k:statistics.median(v) for k,v in a["timings_ms"].items()}
    assert med==a["median_ms"]
    ratio=min(med["native"],med["highs"])/med["prefix"]
    assert abs(ratio-a["speed_ratio"])<1e-12
long=[a["speed_ratio"] for a in rows if a["hours"]>=168]
assert checked==108 and abs(statistics.median(long)-r["long_median_ratio"])<1e-12
assert r["gate_pass"]==bool(statistics.median(long)>=2 and min(long)>=.8)
out={"verified":True,"saved_schedules_checked":checked,"schedule_hours_checked":hours,"source_hours_checked":len(wanted),"scope":"independent selected minute aggregation, source alignment, original constraint checks, objective agreement and timing aggregation; not independent timing repetition","schedule_sha256":hashlib.sha256((ROOT/"schedules.npz").read_bytes()).hexdigest()}
(ROOT/"audit.json").write_text(json.dumps(out,indent=2)+"\n")
print(json.dumps(out))
