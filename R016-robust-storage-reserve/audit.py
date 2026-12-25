"""Independently verify saved traces, numerical constraints and gate."""
import hashlib,json,math,statistics
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parent
src=ROOT.parent/"R015-native-storage-validation"
meta=json.loads((src/"audit.json").read_text())
assert hashlib.sha256((src/"schedules.npz").read_bytes()).hexdigest()==meta["schedule_sha256"]
ref=json.loads((src/"results.json").read_text())
r=json.loads((ROOT/"results.json").read_text())
a=np.load(src/"schedules.npz",allow_pickle=False)
z=np.load(ROOT/"trajectories.npz",allow_pickle=False)
cases={q["case"]:q for q in ref["rows"]};caps={q["case"]:q for q in r["caps"]}
rng=np.random.default_rng(2026122516)
scenarios=("nominal","upper","lower","uniform","alternating","step")
checked=hours=0;errors=[];valid=[]
for i,q in cases.items():
    n=q["hours"];C=q["capacity_kwh"];Pc=.8*q["power_kw"];Pd=q["power_kw"]
    init=.3*C;final=.7*C;g=caps[i]["cap_kw"]
    nom=a[f"load_{i}"];assert np.array_equal(nom,z[f"nom_{i}"])
    hi=1.15*nom+.1;lo=.8*nom
    expect=(nom,hi,lo,lo+rng.random(n)*(hi-lo),
            np.where(np.arange(n)%2==0,hi,lo),np.where(np.arange(n)<n//2,hi,lo))
    reserve=z[f"reserve_{i}"]
    assert reserve.shape==(n+1,) and abs(reserve[-1]-final)<1e-12
    assert min(reserve)>=0 and max(reserve)<=C+1e-9 and reserve[0]<=init+1e-9
    assert abs(g-caps[i]["reference_cap_kw"])<=2e-6*max(1,max(hi))
    # Check the reserve inequalities independently, plus a forward upper-load replay.
    reachable=init
    for t,v in enumerate(hi):
        required=max(v-g,0);available=min(Pc,max(g-v,0))
        assert required<=Pd+1e-9
        increment=.95*available-required/.95
        assert abs(reserve[t]-max(0,reserve[t+1]-increment))<1e-9
        reachable=min(C,reachable+increment)
        assert reachable>=-1e-8
    assert reachable>=final-1e-8
    rows=[row for row in r["rows"] if row["case"]==i]
    assert tuple(row["scenario"] for row in rows)==scenarios
    for row,scenario,expected in zip(rows,scenarios,expect):
        l=z[f"load_{i}_{scenario}"]
        assert np.array_equal(l,expected)
        assert np.all(l<=hi+1e-10) and np.all(l>=lo-1e-10)
        for key in ("candidate","greedy"):
            c,d,s=z[f"{key}_{i}_{scenario}"]
            assert c.shape==d.shape==s.shape==(n,)
            assert np.isfinite(c).all() and np.isfinite(d).all() and np.isfinite(s).all()
            soc=init;tol=5e-7*max(1,C,Pc,Pd,max(l))
            for t,(x,ch,ds,saved) in enumerate(zip(l,c,d,s)):
                grid=x+ch-ds
                if x>g:
                    expected_c=0.;expected_d=x-g
                else:
                    expected_d=0.;available=min(Pc,g-x,max(0.,(C-soc)/.95))
                    expected_c=available if key=="greedy" else min(available,max(0.,(reserve[t+1]-soc)/.95))
                assert abs(ch-expected_c)<=tol and abs(ds-expected_d)<=tol
                soc+=.95*ch-ds/.95
                err=max(0,abs(soc-saved),-ch,-ds,ch-Pc,ds-Pd,-soc,soc-C,-grid,grid-g,reserve[t+1]-soc)
                assert err<=tol
                errors.append(err);hours+=1
            assert soc>=final-tol and abs(soc-row[f"{key}_final_soc_kwh"])<=tol
            assert abs(math.fsum(c)-row[f"{key}_charge_kwh"])<=tol
            assert abs(math.fsum(d)-row[f"{key}_discharge_kwh"])<=tol
            checked+=1
        cc=row["candidate_charge_kwh"];bc=row["greedy_charge_kwh"]
        assert cc<=bc+tol and row["clairvoyant_min_charge_kwh"]<=cc+tol
        assert abs(row["candidate_discharge_kwh"]-row["greedy_discharge_kwh"])<=tol
        if bc>1e-9:
            v=1-cc/bc
            assert abs(v-row["charge_reduction"])<=1e-12
            if scenario!="upper":valid.append(v)
assert checked==r["causal_schedules"]==432 and hours==r["checked_schedule_hours"]==131328
assert len(valid)==r["nonupper_count"]==180
assert abs(statistics.median(valid)-r["median_reduction_nonupper"])<=1e-12
assert r["gate_pass"]==(statistics.median(valid)>=.1)
for name in scenarios:
    rows=[q for q in r["rows"] if q["scenario"]==name and q["charge_reduction"] is not None]
    assert abs(statistics.median(q["charge_reduction"] for q in rows)-r["summary"][name]["median_reduction"])<=1e-12
    for key in ("candidate_charge_kwh","greedy_charge_kwh","clairvoyant_min_charge_kwh"):
        assert abs(math.fsum(q[key] for q in rows)-r["summary"][name][key])<=1e-9
out={"verified":True,"schedules_checked":checked,"hours_checked":hours,
     "max_independent_constraint_residual":max(errors),"source_schedule_sha256":meta["schedule_sha256"],
     "trajectory_sha256":hashlib.sha256((ROOT/"trajectories.npz").read_bytes()).hexdigest(),
     "scope":"independent trace regeneration, reserve inequalities, causal policy action checks, dynamics and aggregation; LP optima retained from experiment, not independently rerun"}
(ROOT/"audit.json").open("x",encoding="utf-8").write(json.dumps(out,indent=2)+"\n")
print(json.dumps(out))
