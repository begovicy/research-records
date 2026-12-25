"""Independent-data check of R014 against native scalar and HiGHS."""
import ctypes,datetime,hashlib,importlib.util,io,json,sys,time,zipfile
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parent
parent=ROOT.parent/"R014-storage-cap-certificate"
def mod(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
reference=mod("r014_exp",parent/"experiment.py")
candidate=mod("r014_solver",parent/"solve.py")
lib=ctypes.CDLL(str(ROOT/"native.dll"))
fn=lib.peak_solve
ptr=ctypes.POINTER(ctypes.c_double)
fn.argtypes=[ptr,ctypes.c_size_t,ctypes.c_double,ctypes.c_double,ptr]
fn.restype=ctypes.c_double
def native(l,C,P):
    l=np.ascontiguousarray(l,dtype=np.float64)
    if l.ndim!=1 or len(l)==0 or not np.isfinite(l).all() or (l<0).any() or not np.isfinite([C,P]).all() or min(C,P)<0:raise ValueError("invalid input")
    out=np.empty((3,len(l)),dtype=np.float64)
    g=fn(l.ctypes.data_as(ptr),len(l),C,P,out.ctypes.data_as(ptr))
    # Match candidate output work, including independent feasibility residual.
    c,d,s=out;grid=l+c-d
    err=max(0.,float(np.max(c-P)),float(np.max(d-P)),float(-np.min(s)),float(np.max(s-C)),float(C/2-s[-1]),float(np.max(grid-g)),float(-np.min(grid)))
    if err>5e-7*max(1.,C,P,float(l.max())):raise ArithmeticError("native infeasible")
    return g,c,d,s
def prefix(l,C,P):
    z=candidate.solve(l,C,P)
    return z["peak_cap_kw"],z["charge_kw"],z["discharge_kw"],z["soc_kwh"]
def load():
    m=json.loads((ROOT/"sources.json").read_text())
    assert hashlib.sha256((ROOT/"source.zip").read_bytes()).hexdigest()==m["sha256"]
    with zipfile.ZipFile(ROOT/"source.zip") as z, z.open(m["member"]) as f:
        assert f.readline().decode().strip().split(";")[:3]==["Date","Time","Global_active_power"]
        first=None;prev=None;total=0;cur=None;count=0;good=0;val=0.;hours=[];starts=[]
        for raw in f:
            da,ti,power,*_=raw.decode().strip().split(";")
            d,mo,yr=map(int,da.split("/"));hr,mi,se=map(int,ti.split(":"))
            t=datetime.datetime(yr,mo,d,hr,mi,se)
            if prev is not None:assert t-prev==datetime.timedelta(minutes=1),(prev,t)
            else:first=t
            prev=t;total+=1;h=t.replace(minute=0,second=0)
            if h!=cur:
                if cur is not None:
                    starts.append(cur);hours.append(val/60 if count==60 and good==60 else np.nan)
                cur=h;count=good=0;val=0.
            count+=1
            if power not in ("?",""):
                a=float(power)
                if np.isfinite(a) and a>=0:good+=1;val+=a
        starts.append(cur);hours.append(val/60 if count==60 and good==60 else np.nan)
    assert total==2075259,total
    v=np.array(hours)
    print("Verified source minutes:",total,"complete hours:",int(np.isfinite(v).sum()),flush=True)
    rng=np.random.default_rng(2026122515);bad=np.r_[0,np.cumsum(~np.isfinite(v))]
    for n in (24,168,720):
        avail=np.flatnonzero(bad[n:]==bad[:-n])
        for _ in range(6):
            assert len(avail)>0
            t=int(rng.choice(avail));avail=avail[(avail+n<=t)|(avail>=t+n)]
            for C,P in ((2.,1.),(10.,3.)):
                yield t,starts[t].isoformat(),v[t:t+n].copy(),C,P
def main():
    rng=np.random.default_rng(2026122516);rows=[];arrays={}
    names=("prefix","native","highs")
    for i,(t,date,l,C,P) in enumerate(load()):
        funcs={"prefix":lambda:prefix(l,C,P),"native":lambda:native(l,C,P),"highs":lambda:reference.lp(l,C,P)}
        for f in funcs.values():reference.check(l,C,P,f())
        tm={k:[] for k in names};sol={};maxres=0.
        for _ in range(5):
            for k in rng.permutation(names):
                st=time.perf_counter_ns();z=funcs[k]();tm[k].append((time.perf_counter_ns()-st)/1e6)
                maxres=max(maxres,max(reference.check(l,C,P,z).values()));sol[k]=z
        err=max(abs(sol[k][0]-sol["highs"][0]) for k in names)
        assert err<=2e-6*max(1.,float(l.max())),(i,err)
        med={k:float(np.median(v)) for k,v in tm.items()}
        fastest=min(("native","highs"),key=med.get)
        rows.append({"case":i,"start_hour":t,"date":date,"hours":len(l),"capacity_kwh":C,"power_kw":P,"peaks_kw":{k:float(z[0]) for k,z in sol.items()},"max_objective_error_kw":float(err),"max_constraint_residual":maxres,"timings_ms":tm,"median_ms":med,"fastest_reference":fastest,"speed_ratio":med[fastest]/med["prefix"]})
        arrays[f"load_{i}"]=l
        for k,z in sol.items():arrays[f"{k}_{i}"]=np.stack(z[1:])
        if (i+1)%12==0:print("Cases verified:",i+1,flush=True)
    assert len(rows)==36
    summary={}
    for n in (24,168,720):
        x=np.array([a["speed_ratio"] for a in rows if a["hours"]==n])
        summary[str(n)]={"cases":len(x),"median_speed_ratio":float(np.median(x)),"minimum_speed_ratio":float(x.min())}
    long=[a["speed_ratio"] for a in rows if a["hours"]>=168]
    result={"cases":len(rows),"timed_calls":len(rows)*15,"hour_checks":sum(a["hours"]*15 for a in rows),"max_objective_error_kw":max(a["max_objective_error_kw"] for a in rows),"max_constraint_residual":max(a["max_constraint_residual"] for a in rows),"numpy":np.__version__,"scipy":reference.scipy.__version__,"native_compiler":"rustc -O, edition 2021","summaries":summary,"long_median_ratio":float(np.median(long)),"long_min_ratio":min(long),"gate_pass":bool(np.median(long)>=2 and min(long)>=.8),"rows":rows}
    np.savez_compressed(ROOT/"schedules.npz",**arrays)
    (ROOT/"results.json").open("x",encoding="utf-8").write(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print(json.dumps({k:v for k,v in result.items() if k!="rows"},indent=2),flush=True)
if __name__=="__main__":main()
