import sys, json, gzip, hashlib, time
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/"R005-structural-solver-audit"/"_deps"))
import numpy as np
import scipy
from scipy import sparse
from scipy.sparse.linalg import cg,splu,LinearOperator
METHODS=("cg64","jacobi64","lu64","mixed")
SEED=2026122507

def load(row):
    raw=(ROOT/"data"/(row["name"]+".txt.gz")).read_bytes()
    assert hashlib.sha256(raw).hexdigest()==row["sha256"]
    e=np.array([tuple(map(int,l.split())) for l in gzip.decompress(raw).decode("ascii").splitlines() if l.strip() and not l.startswith("#")])
    nodes,ij=np.unique(e,return_inverse=True)
    e=np.sort(ij.reshape(-1,2),axis=1)
    e=np.unique(e[e[:,0]!=e[:,1]],axis=0)
    assert len(nodes)==row["nodes"]
    u,v=e.T;n=len(nodes)
    adj=sparse.csr_matrix((np.ones(2*len(e)),(np.r_[u,v],np.r_[v,u])),shape=(n,n))
    L=sparse.diags(np.asarray(adj.sum(axis=1)).ravel(),format="csr")-adj
    return L,u,v

def jacobi(A):
    d=1/A.diagonal()
    return LinearOperator(A.shape,matvec=lambda z:d*z,dtype=d.dtype)

def callcg(A,b,M,rtol,maxiter,x0=None):
    count=[0]
    def cb(x):count[0]+=1
    x,info=cg(A,b,M=M,rtol=rtol,atol=0,maxiter=maxiter,x0=x0,callback=cb)
    return x,int(info),count[0]

def solve(A,B,method):
    counts=[];fallbacks=0
    if method=="lu64":
        X=splu(A.tocsc()).solve(B)
        return X,{"iterations":[],"fallbacks":0,"solver_info":[]}
    M=jacobi(A) if method!="cg64" else None
    if method=="mixed":
        A32=A.astype(np.float32);M32=jacobi(A32)
        assert A32.dtype==np.float32
    X=[];infos=[]
    for b in B.T:
        if method!="mixed":
            x,info,n=callcg(A,b,M,2e-11,20000)
        else:
            x=np.zeros_like(b);n=0;info=0
            target=2e-11*np.linalg.norm(b)
            for _ in range(4):
                r=b-A@x
                if np.linalg.norm(r)<=target:break
                d,ii,k=callcg(A32,r.astype(np.float32),M32,1e-3,2000)
                assert d.dtype==np.float32
                n+=k
                if not np.isfinite(d).all():break
                x+=d.astype(np.float64)
            if np.linalg.norm(b-A@x)>target or not np.isfinite(x).all():
                fallbacks+=1
                x,info,k=callcg(A,b,M,2e-11,20000,x if np.isfinite(x).all() else None);n+=k
        X.append(x);counts.append(n);infos.append(info)
    return np.stack(X,axis=1),{"iterations":counts,"fallbacks":fallbacks,"solver_info":infos}

def check(X,B,truth,u,v,mu):
    Y=mu*X.copy()
    flux=X[u]-X[v]
    np.add.at(Y,u,flux);np.add.at(Y,v,-flux)
    residual=float(np.max(np.linalg.norm(Y-B,axis=0)/np.linalg.norm(B,axis=0)))
    forward=float(np.max(np.linalg.norm(X-truth,axis=0)/np.linalg.norm(truth,axis=0)))
    return {"residual":residual,"forward_error":forward,"pass":bool(np.isfinite(residual) and np.isfinite(forward) and residual<=1e-10 and forward<=1e-6)}

def main():
    rng=np.random.default_rng(SEED);rows=[]
    for source in json.loads((ROOT/"sources.json").read_text()):
        L,u,v=load(source);n=L.shape[0]
        for mu in (.01,.0001):
            A=L+mu*sparse.eye(n,format="csr")
            truth=rng.normal(size=(n,3));B=A@truth
            for m in METHODS:solve(A,B,m)
            raw={m:[] for m in METHODS}
            for _ in range(3):
                for m in rng.permutation(METHODS):
                    t=time.perf_counter_ns()
                    X,meta=solve(A,B,m)
                    ms=(time.perf_counter_ns()-t)/1e6
                    raw[m].append({"ms":ms,**meta,**check(X,B,truth,u,v,mu)})
            stats={m:{"median_ms":float(np.median([z["ms"] for z in rr])),"all_pass":all(z["pass"] for z in rr),"max_residual":max(z["residual"] for z in rr),"max_forward_error":max(z["forward_error"] for z in rr),"fallbacks":sum(z["fallbacks"] for z in rr)} for m,rr in raw.items()}
            valid=[m for m in METHODS[:-1] if stats[m]["all_pass"]]
            best=min(valid,key=lambda m:stats[m]["median_ms"])
            ratio=stats[best]["median_ms"]/stats["mixed"]["median_ms"]
            rows.append({"name":source["name"],"nodes":n,"unique_nonloop_edges":len(u),"mu":mu,"nnz":A.nnz,"stats":stats,"best_baseline":best,"speedup":ratio,"raw":raw})
            print(source["name"],mu,"best",best,"ratio",round(ratio,4),"mixed",stats["mixed"],flush=True)
    speeds=[r["speedup"] for r in rows]
    gate=len(rows)==6 and all(r["stats"]["mixed"]["all_pass"] for r in rows) and np.median(speeds)>=1.2 and min(speeds)>=.85
    result={"seed":SEED,"scipy":scipy.__version__,"numpy":np.__version__,"cases":len(rows),"timed_batches":len(rows)*12,"rhs_solutions":len(rows)*12*3,"median_speedup":float(np.median(speeds)),"gate_pass":bool(gate),"rows":rows}
    (ROOT/"results.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print(json.dumps({k:v for k,v in result.items() if k!="rows"}),flush=True)
if __name__=="__main__":main()
