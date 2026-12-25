"""R016: compare robust cap and reserve policy against independent LPs."""
import hashlib,json,math,sys
from pathlib import Path
import numpy as np
from reserve import plan,replay
ROOT=Path(__file__).resolve().parent
dep=ROOT.parent/"R005-structural-solver-audit"/"_deps"
if dep.exists():sys.path.insert(0,str(dep))
import scipy
from scipy.optimize import linprog
from scipy.sparse import coo_matrix
ETA=.95
SCENARIOS=("nominal","upper","lower","uniform","alternating","step")
def load():
    src=ROOT.parent/"R015-native-storage-validation"
    a=json.loads((src/"audit.json").read_text())
    m=json.loads((src/"sources.json").read_text())
    assert a["verified"] and a["saved_schedules_checked"]==108
    assert hashlib.sha256((src/"source.zip").read_bytes()).hexdigest()==m["sha256"]
    assert hashlib.sha256((src/"schedules.npz").read_bytes()).hexdigest()==a["schedule_sha256"]
    r=json.loads((src/"results.json").read_text())
    z=np.load(src/"schedules.npz",allow_pickle=False)
    assert len(r["rows"])==36
    for row in r["rows"]:
        l=z[f'load_{row["case"]}']
        assert l.shape==(row["hours"],) and np.all(np.isfinite(l)) and min(l)>=0
        yield row,l
def lp(l,C,Pc,Pd,s0,sf,cap=None):
    # independently optimize charge/discharge, SOC and cap with sparse constraints
    n=len(l);t=np.arange(n);one=np.ones(n);peak=3*n
    eq=coo_matrix((np.r_[-ETA*one,one/ETA,one,-one[1:]],
        (np.r_[t,t,t,t[1:]],np.r_[t,t+n,t+2*n,t[:-1]+2*n])),
        shape=(n,3*n+1)).tocsr()
    rhs=np.zeros(n);rhs[0]=s0
    ub=coo_matrix((np.r_[one,-one,-one,-one,one],
        (np.r_[t,t,t,t+n,t+n],np.r_[t,t+n,np.full(n,peak),t,t+n])),
        shape=(2*n,3*n+1)).tocsr()
    obj=np.zeros(3*n+1)
    if cap is None:obj[-1]=1
    else:obj[:n]=1
    bounds=[(0,Pc)]*n+[(0,Pd)]*n+[(0,C)]*(n-1)+[(sf,C),((0,None) if cap is None else (cap,cap))]
    z=linprog(obj,A_ub=ub,b_ub=np.r_[-l,l],A_eq=eq,b_eq=rhs,bounds=bounds,method="highs")
    if not z.success:raise RuntimeError(z.message)
    return float(z.x[-1]),float(np.sum(z.x[:n]))
def check(l,C,Pc,Pd,s0,sf,g,z,r):
    c,d,s,grid=(np.asarray(z[k]) for k in ("charge_kw","discharge_kw","soc_kwh","grid_kw"))
    errors=[np.max(np.abs(s-(s0+np.cumsum(ETA*c-d/ETA)))),
            np.max(np.abs(grid-(l+c-d))),np.max(c-Pc),np.max(d-Pd),
            -min(c),-min(d),-min(s),np.max(s-C),sf-s[-1],np.max(grid-g),-min(grid),
            np.max(np.asarray(r[1:])-s)]
    err=float(max(0.,*errors))
    assert err<=5e-7*max(1,C,Pc,Pd,max(l)),err
    assert np.all(c*d==0)
    return err
def main():
    rng=np.random.default_rng(2026122516);rows=[];arrays={};caps=[]
    for a,nom in load():
        i=a["case"];n=len(nom);C=a["capacity_kwh"];P=a["power_kw"]
        Pc=.8*P;Pd=P;s0=.3*C;sf=.7*C
        lower=.8*nom;upper=1.15*nom+.1
        pl=plan(upper,C,Pc,Pd,s0,sf);g=pl["cap_kw"]
        ref,_=lp(upper,C,Pc,Pd,s0,sf)
        gap=abs(g-ref)
        assert gap<=2e-6*max(1,float(max(upper))),(i,g,ref)
        caps.append({"case":i,"hours":n,"cap_kw":g,"reference_cap_kw":ref,"objective_gap_kw":gap})
        traces=[nom,upper,lower,lower+rng.random(n)*(upper-lower),
                np.where(np.arange(n)%2==0,upper,lower),
                np.where(np.arange(n)<n//2,upper,lower)]
        arrays[f"nom_{i}"]=nom;arrays[f"reserve_{i}"]=np.array(pl["reserve_kwh"])
        for name,l in zip(SCENARIOS,traces):
            c=replay(pl,l);b=replay(pl,l,greedy=True)
            tol=5e-7*max(1,C,Pc,Pd,max(l))
            ec=check(l,C,Pc,Pd,s0,sf,g,c,pl["reserve_kwh"])
            eb=check(l,C,Pc,Pd,s0,sf,g,b,pl["reserve_kwh"])
            _,oracle=lp(l,C,Pc,Pd,s0,sf,cap=g)
            cc=c["charge_kwh"];bc=b["charge_kwh"]
            assert cc<=bc+tol and oracle<=cc+tol,(i,name,cc,bc,oracle)
            red=1-cc/bc if bc>1e-9 else None
            rows.append({"case":i,"hours":n,"scenario":name,"candidate_charge_kwh":cc,
                         "greedy_charge_kwh":bc,"clairvoyant_min_charge_kwh":oracle,
                         "candidate_discharge_kwh":c["discharge_kwh"],"greedy_discharge_kwh":b["discharge_kwh"],
                         "candidate_final_soc_kwh":c["soc_kwh"][-1],"greedy_final_soc_kwh":b["soc_kwh"][-1],
                         "max_constraint_residual":max(ec,eb),"charge_reduction":red})
            arrays[f"load_{i}_{name}"]=l
            for key,z in (("candidate",c),("greedy",b)):
                arrays[f"{key}_{i}_{name}"]=np.array([z["charge_kw"],z["discharge_kw"],z["soc_kwh"]])
        if (i+1)%6==0:print("Verified cases:",i+1,flush=True)
    assert len(rows)==216
    valid=[a["charge_reduction"] for a in rows if a["scenario"]!="upper" and a["charge_reduction"] is not None]
    summaries={}
    for name in SCENARIOS:
        q=[a for a in rows if a["scenario"]==name and a["charge_reduction"] is not None]
        summaries[name]={"cases":len(q),"median_reduction":float(np.median([a["charge_reduction"] for a in q])),
                         "candidate_charge_kwh":float(sum(a["candidate_charge_kwh"] for a in q)),
                         "greedy_charge_kwh":float(sum(a["greedy_charge_kwh"] for a in q)),
                         "clairvoyant_min_charge_kwh":float(sum(a["clairvoyant_min_charge_kwh"] for a in q))}
    result={"cases":len(caps),"scenarios":len(rows),"causal_schedules":len(rows)*2,
            "clairvoyant_lps":len(rows),"upper_path_lps":len(caps),"checked_schedule_hours":sum(a["hours"]*2 for a in rows),
            "max_cap_gap_kw":max(a["objective_gap_kw"] for a in caps),
            "max_constraint_residual":max(a["max_constraint_residual"] for a in rows),
            "median_reduction_nonupper":float(np.median(valid)),"nonupper_count":len(valid),
            "gate_pass":bool(np.median(valid)>=.1),"numpy":np.__version__,"scipy":scipy.__version__,
            "summary":summaries,"caps":caps,"rows":rows}
    np.savez_compressed(ROOT/"trajectories.npz",**arrays)
    (ROOT/"results.json").open("x",encoding="utf-8").write(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print(json.dumps({k:v for k,v in result.items() if k not in ("caps","rows")},indent=2),flush=True)
if __name__=="__main__":main()
