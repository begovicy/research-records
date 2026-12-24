"""Independently score stored schedules using transition boundaries."""
import json
from pathlib import Path
import numpy as np
from experiment import load,TRAIN
p=Path(__file__).parent
r=json.loads((p/"results.json").read_text())
v,names=load()
x=v[TRAIN:]
s=np.where(np.isnan(x),-1,(x>=np.array(r["thresholds"])).astype(int))
events=[]
for j in range(s.shape[1]):
    state=s[:,j]
    bounds=np.r_[0,np.flatnonzero(state[1:]!=state[:-1])+1,len(state)]
    for a,b in zip(bounds[:-1],bounds[1:]):
        if a and b<len(state) and state[a]==1 and state[a-1]==0 and state[b]==0:
            events.append((j,a,b))
assert len(events)==r["test_episodes"]
assert sum(b-a<=3 for j,a,b in events)==r["test_short_episodes"]
checked=0
with np.load(p/"selection_masks.npz",allow_pickle=False) as z:
    for budget,methods in r["results"].items():
        for method,data in methods.items():
            for i,run in enumerate(data["runs"]):
                mask=np.unpackbits(z[f"k{budget}_{method}_{101+i}"],axis=0)[:len(s)].astype(bool)
                assert np.all(mask.sum(axis=1)==int(budget))
                hits=[(b-a<=3,bool(mask[a:b,j].any())) for j,a,b in events]
                assert sum(h for short,h in hits)==run["all_detected"]
                assert sum(h for short,h in hits if short)==run["short_detected"]
                assert int((mask&(s>=0)).sum())==run["valid_observations"]
                checked+=1
out={"verified_schedules":checked,"episodes":len(events),"short_episodes":int(sum(b-a<=3 for j,a,b in events)),"checks":"independent transition-boundary scoring; exact budget and observation counts"}
(p/"audit.json").write_text(json.dumps(out,indent=2)+"\n")
print(out)
for m,d in r["results"]["3"].items():
    print(m,d["mean"]["short_detected"],d["mean"]["short_recall"],d["mean"]["all_recall"],d["mean"]["short_recall_by_year"])
print("raw",r["raw_station_hours"],"missing",r["missing_pm25"],"train",r["train_hours"],"test",r["test_hours"])
