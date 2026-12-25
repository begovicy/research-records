import csv,io,hashlib,json
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parent
TRAIN=8640;TEST=11520;LAGS=(0,1,2,3,6,12,24,48,168)
METHODS=("persist","daily","fixed","rolling30","rolling90","global","group","shrink")
def read(src):
    raw=(ROOT/"data"/(src["name"]+".csv")).read_bytes()
    assert hashlib.sha256(raw).hexdigest()==src["sha256"]
    rows=list(csv.DictReader(io.StringIO(raw.decode("utf-8"))))
    dt=np.array([r["date"] for r in rows],dtype="datetime64[h]")
    assert len(dt)==src["rows"] and np.all(np.diff(dt)==np.timedelta64(1,"h"))
    a=np.array([[float(r[c]) for c in ("HUFL","HULL","MUFL","MULL","LUFL","LULL","OT")] for r in rows])
    assert np.isfinite(a).all()
    return a,dt
def features(a,dt):
    n=len(a);ids=np.arange(168,n)
    hour=dt[ids].astype("int64")%24;week=(dt[ids].astype("datetime64[D]").astype("int64")+3)%7
    x=np.concatenate([a[ids-l] for l in LAGS]+[np.stack([np.sin(hour*2*np.pi/24),np.cos(hour*2*np.pi/24),np.sin(week*2*np.pi/7),np.cos(week*2*np.pi/7)],axis=1)],axis=1)
    return ids,x
def fit(x,y,lam):
    mu=x.mean(axis=0);sd=x.std(axis=0);sd[sd<1e-12]=1
    z=(x-mu)/sd;ym=y.mean()
    w=np.linalg.solve(z.T@z+lam*np.eye(z.shape[1]),z.T@(y-ym))
    return mu,sd,ym,w
def pred(m,x):
    mu,sd,ym,w=m
    return ym+(x-mu)/sd@w
def run(a,dt,h):
    ids,X=features(a,dt);y=a[:,6];end=len(y)-h
    origins=ids[ids<end]
    X=X[:len(origins)]
    Y=y[origins+h]-y[origins]
    initial=origins+h<TRAIN
    val=(origins>=TRAIN)&(origins+h<TEST)
    test=origins>=TEST
    assert initial.any() and val.any() and test.any()
    fixed={}
    for lam in (1.,10.,100.):
        m=fit(X[initial],Y[initial],lam)
        f=y[origins]+pred(m,X)
        fixed[lam]=f
    lam=min(fixed,key=lambda l:np.mean(abs(fixed[l][val]-y[origins[val]+h])))
    arr=np.full((len(origins),len(METHODS)),np.nan)
    arr[:,0]=y[origins]
    arr[:,1]=y[origins+h-24]
    arr[:,2]=fixed[lam]
    for j,days in ((3,30),(4,90)):
        for t in range(TRAIN,end,24):
            last=t-h-168+1
            first=max(0,last-days*24)
            assert last>first and origins[last-1]+h<=t
            m=fit(X[first:last],Y[first:last],lam)
            lo=t-168;hi=min(lo+24,len(origins))
            arr[lo:hi,j]=y[origins[lo:hi]]+pred(m,X[lo:hi])
    target=y[origins+h]
    base=min((2,3,4),key=lambda j:np.mean(abs(arr[val,j]-target[val])))
    err=target-arr[:,base]
    change=y[origins]-y[origins-24]
    cuts=np.quantile(change[initial],[1/3,2/3]);group=np.searchsorted(cuts,change,side="right")
    for i in np.where(test)[0]:
        last=i-h+1;first=max(TRAIN-168,last-168)
        old=err[first:last];assert origins[last-1]+h<=origins[i] and np.isfinite(old).all()
        glob=float(old.mean());match=old[group[first:last]==group[i]]
        loc=float(match.mean()) if len(match) else glob
        w=len(match)/(len(match)+48)
        arr[i,5:]=arr[i,base]+np.array([glob,loc,w*loc+(1-w)*glob])
    assert np.isfinite(arr[test]).all()
    return origins[test],target[test],arr[test],{"lambda":lam,"backbone":METHODS[base]}
def main():
    manifest=json.loads((ROOT/"sources.json").read_text())
    rows=[];arrays={};prefix=False
    for s in manifest:
        a,dt=read(s)
        for h in (6,24):
            origins,y,p,meta=run(a,dt,h)
            if s["name"]=="ETTh1" and h==24:
                o0,y0,p0,m0=run(a[:TEST+96+h],dt[:TEST+96+h],h)
                assert np.array_equal(o0,origins[:96]) and np.array_equal(y0,y[:96]) and m0==meta
                assert np.allclose(p0,p[:96],rtol=1e-12,atol=1e-11)
                prefix=True
            e=abs(p-y[:,None])
            stats={m:{"mae":float(e[:,j].mean()),"rmse":float(np.sqrt(np.mean(e[:,j]**2))),"p90":float(np.quantile(e[:,j],.9))} for j,m in enumerate(METHODS)}
            best=min(METHODS[:-1],key=lambda m:stats[m]["mae"])
            reduction=1-stats["shrink"]["mae"]/stats[best]["mae"]
            tail=stats["shrink"]["p90"]/stats[best]["p90"]
            row={"site":s["name"],"horizon":h,"n":len(y),**meta,"stats":stats,"best_baseline":best,"mae_reduction":reduction,"p90_ratio":tail}
            rows.append(row);key=f'{s["name"]}_{h}'
            arrays[key+"_origins"]=origins;arrays[key+"_target"]=y;arrays[key+"_predictions"]=p
            print(key,"n",len(y),"best",best,"candidate improvement",round(reduction*100,3),"p90 ratio",round(tail,4),flush=True)
    result={"numpy":np.__version__,"methods":list(METHODS),"cases":len(rows),"forecast_origins":sum(r["n"] for r in rows),"prefix_invariance":prefix,"gate_pass":sum(r["mae_reduction"]>=.05 for r in rows)>=3 and all(r["p90_ratio"]<=1.05 for r in rows),"rows":rows}
    np.savez_compressed(ROOT/"predictions.npz",**arrays)
    (ROOT/"results.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print(json.dumps({k:v for k,v in result.items() if k!="rows"}),flush=True)
if __name__=="__main__":main()
