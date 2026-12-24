"""Enumerate periodic-schedule phase sensitivity on frozen R002 event labels."""
from pathlib import Path
import json
import numpy as np
from experiment import load,TRAIN,states,episodes
ROOT=Path(__file__).parent
def main():
    values,names=load()
    r=json.loads((ROOT/"results.json").read_text(encoding="utf-8"))
    s=states(values[TRAIN:],np.array(r["thresholds"]))
    _,_,_,events=episodes(s)
    assert len(events)==r["test_episodes"]
    j=np.array([e["station"] for e in events]);start=np.array([e["start"] for e in events])
    d=np.array([e["end"]-e["start"] for e in events]);short=d<=3
    rng=np.random.default_rng(2026122502)
    perms=[rng.permutation(12) for _ in range(64)]
    output={}
    for k in (2,3,6):
        period=12//k
        rows=[]
        expected=np.minimum(1,d/period)
        for i,perm in enumerate(perms):
            phase=np.empty(12,dtype=int);phase[perm]=np.arange(12)//k
            hits=[]
            for shift in range(period):
                matched=((phase[j]+shift-start)%period)<d
                hits.append(matched)
                rows.append({"permutation":i,"phase":shift,"short_recall":float(matched[short].mean()),"all_recall":float(matched.mean())})
            assert np.allclose(np.mean(hits,axis=0),expected,rtol=0,atol=1e-15)
        measured=np.array([a["short_recall"] for a in rows])
        cand=r["results"][str(k)]["new_short"]["mean"]["short_recall"]
        output[str(k)]={"schedules":len(rows),"phase_expected_short_recall":float(expected[short].mean()),
          "phase_expected_all_recall":float(expected.mean()),"short_recall_min":float(measured.min()),
          "short_recall_median":float(np.median(measured)),"short_recall_max":float(measured.max()),
          "candidate_short_recall":cand,"candidate_exceeds_phase_count":int((cand>measured).sum()),"rows":rows}
        print(k,json.dumps({n:v for n,v in output[str(k)].items() if n!="rows"}))
    (ROOT/"phase_audit.json").write_text(json.dumps({"status":"post-hoc","seed":2026122502,"cases":output},indent=2)+"\n",encoding="utf-8")
if __name__=="__main__":main()
