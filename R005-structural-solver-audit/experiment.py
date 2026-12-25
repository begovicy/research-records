import sys,json,time,platform
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/"_deps"))
import numpy as np
import scipy
from scipy.linalg import lapack
SEED=2026122505
METHODS=("fp64","mixed_raw","mixed_scaled","screened")
TOL=1e-13
FTOL=1e-6

def matrix(m,regime,rng):
    n=m*m; A=np.zeros((n,n))
    for i in range(m):
        for j in range(m):
            a=i*m+j
            A[a,a]=4.
            for u,v in ((i-1,j),(i+1,j),(i,j-1),(i,j+1)):
                if regime=="periodic":
                    A[a,(u%m)*m+v%m]=-1.
                elif 0<=u<m and 0<=v<m:A[a,u*m+v]=-1.
    if regime=="periodic":
        A[np.diag_indices(n)]+=1e-7
    elif regime=="scaled":
        d=10**rng.uniform(-3,3,n)
        A*=d[:,None]*d[None,:]
    return A

def factor(A,dtype):
    mat=np.array(A,dtype=dtype,order="F",copy=True)
    potrf=lapack.get_lapack_funcs("potrf",(mat,))
    L,info=potrf(mat,lower=True,overwrite_a=True,clean=False)
    assert L.dtype==np.dtype(dtype)
    return L,int(info)
def solve(L,b):
    rhs=np.array(b,dtype=L.dtype,order="F",copy=True)
    x,info=lapack.get_lapack_funcs("potrs",(L,))(L,rhs,lower=True,overwrite_b=True)
    if info:raise RuntimeError(info)
    assert x.dtype==L.dtype
    return x.astype(np.float64)
def berr(A,b,x,absA):
    residual=b-A@x
    den=absA@np.abs(x)+np.abs(b)
    return float(np.max(np.abs(residual)/np.maximum(den,np.finfo(float).tiny))),residual

def run(A,b,method):
    absA=np.abs(A)
    def fallback(reason,it=0,rcond=None):
        L,info=factor(A,np.float64)
        if info:raise RuntimeError(("FP64 factor",info))
        x=solve(L,b)
        return x,{"fallback":reason,"iterations":it,"rcond":rcond,"factor_dtype":str(L.dtype)}
    if method=="fp64":
        x,meta=fallback(None);return x,meta
    d=1/np.sqrt(np.diag(A)) if method!="mixed_raw" else np.ones(A.shape[0])
    As=A*d[:,None]*d[None,:]
    L,info=factor(As,np.float32)
    if info:return fallback("fp32_factor_failure")
    rc=None
    if method=="screened":
        anorm=float(np.max(np.sum(np.abs(As),axis=0)))
        rc,info=lapack.get_lapack_funcs("pocon",(L,))(L,anorm,uplo="L")
        rc=float(rc)
        if info or not np.isfinite(rc) or rc<10*np.finfo(np.float32).eps:
            return fallback("condition_screen",rcond=rc)
    x=d[:,None]*solve(L,d[:,None]*b)
    for it in range(9):
        e,r=berr(A,b,x,absA)
        if np.isfinite(e) and e<=TOL:
            return x,{"fallback":None,"iterations":it,"rcond":rc,"factor_dtype":str(L.dtype)}
        if it==8 or not np.isfinite(e):break
        x+=d[:,None]*solve(L,d[:,None]*r)
    return fallback("refinement_limit",it,rc)

def validate(A,b,x,truth):
    e,r=berr(A,b,x,np.abs(A))
    f=float(np.max(np.linalg.norm(x-truth,axis=0)/np.linalg.norm(truth,axis=0)))
    return {"backward_error":e,"forward_error":f,"pass":bool(np.isfinite(e) and np.isfinite(f) and e<=TOL and f<=FTOL)}

def main():
    rng=np.random.default_rng(SEED);rows=[]
    for m in (24,32,40):
        for regime in ("uniform","scaled","periodic"):
            A=matrix(m,regime,rng)
            assert np.array_equal(A,A.T)
            truth=rng.normal(size=(m*m,4))
            b=A@truth
            for method in METHODS:run(A,b,method)
            measures={method:[] for method in METHODS}
            for _ in range(5):
                for method in rng.permutation(METHODS):
                    t=time.perf_counter_ns()
                    x,meta=run(A,b,str(method))
                    elapsed=(time.perf_counter_ns()-t)/1e6
                    measures[str(method)].append({"ms":elapsed,**meta,**validate(A,b,x,truth)})
            stats={k:{"median_ms":float(np.median([v["ms"] for v in vs])),"all_pass":all(v["pass"] for v in vs),"max_forward_error":max(v["forward_error"] for v in vs),"fallbacks":sum(v["fallback"] is not None for v in vs)} for k,vs in measures.items()}
            valid=[k for k in METHODS[:-1] if stats[k]["all_pass"]]
            best=min(valid,key=lambda k:stats[k]["median_ms"]) if valid else None
            speed=stats[best]["median_ms"]/stats["screened"]["median_ms"] if best else None
            row={"grid":m,"n":m*m,"regime":regime,"stats":stats,"best_baseline":best,"speedup":speed,"raw":measures}
            rows.append(row)
            print(m,regime,best,round(speed,3) if speed else None,stats["screened"],flush=True)
    speeds=[r["speedup"] for r in rows if r["speedup"] is not None]
    gate=len(speeds)==9 and all(r["stats"]["screened"]["all_pass"] for r in rows) and np.median(speeds)>=1.2 and min(speeds)>=.85
    out={"seed":SEED,"numpy":np.__version__,"scipy":scipy.__version__,"platform":platform.platform(),"cases":len(rows),"timed_solves":len(rows)*5*len(METHODS),"candidate_median_speedup":float(np.median(speeds)) if speeds else None,"gate_pass":bool(gate),"rows":rows}
    (ROOT/"results.json").write_text(json.dumps(out,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print(json.dumps({k:v for k,v in out.items() if k!="rows"}),flush=True)
if __name__=="__main__":main()
