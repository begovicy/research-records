"""Validate the standalone prototype on archived real-load cases and edge inputs."""
import json,subprocess,sys,tempfile
from pathlib import Path
import numpy as np
from solve import solve
R=Path(__file__).resolve().parent
r=json.loads((R/"results.json").read_text())
z=np.load(R/"schedules.npz",allow_pickle=False)
maxerr=0.
for row in r["rows"]:
    l=z[f"load_{row['case']}"]
    q=solve(l,row["capacity_kwh"],row["power_kw"])
    err=abs(q["peak_cap_kw"]-row["peaks_kw"]["highs"])
    assert err<=2e-6*max(1.,float(l.max()))
    maxerr=max(maxerr,err)
    assert np.allclose(q["grid_kw"],l+q["charge_kw"]-q["discharge_kw"])
    assert np.allclose(np.diff(np.r_[row["capacity_kwh"]/2,q["soc_kwh"]]),.95*q["charge_kw"]-q["discharge_kw"]/.95)
assert solve([0,0],2,1)["peak_cap_kw"]==0
assert solve([1,4,2],0,1)["peak_cap_kw"]==4
assert solve([1,4,2],10,0)["peak_cap_kw"]==4
assert abs(solve([2,2,2],2,1)["peak_cap_kw"]-2)<1e-6
assert abs(solve([0,2],2,2,0,0,1,1)["peak_cap_kw"]-1)<1e-6
assert abs(solve([2],2,2,2,0,1,1)["peak_cap_kw"])<1e-6
invalid=[([],2,1),([float("nan")],2,1),([-1],2,1),([[1]],2,1),([1],-1,1),([1],2,-1),([1],2,1,0,1),([1],2,1,1,0,0,1)]
for args in invalid:
    try:solve(*args)
    except ValueError:pass
    else:raise AssertionError(args)
with tempfile.TemporaryDirectory() as d:
    d=Path(d);(d/"input.csv").write_text("demand_kw\n0\n2\n0\n",encoding="utf-8")
    cmd=[sys.executable,str(R/"solve.py"),str(d/"input.csv"),"--capacity-kwh","2","--power-kw","1","--output",str(d/"out.json")]
    a=subprocess.run(cmd,capture_output=True,text=True,check=True)
    q=json.loads((d/"out.json").read_text());assert len(q["grid_kw"])==3
    b=subprocess.run(cmd,capture_output=True,text=True);assert b.returncode!=0
out={"verified":True,"real_load_cases":len(r["rows"]),"edge_cases":6,"invalid_input_cases":len(invalid),"cli_smoke":True,"refuses_overwrite":True,"max_objective_error_kw":maxerr,"scope":"standalone offline prototype validation using saved schedules; no independent external dataset or physical battery"}
(R/"prototype-validation.json").open("x",encoding="utf-8").write(json.dumps(out,indent=2)+"\n")
print(json.dumps(out,indent=2))
