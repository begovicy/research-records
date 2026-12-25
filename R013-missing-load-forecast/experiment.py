import csv,datetime,hashlib,json
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parent
NAMES=("persistence","target_only","full_zero","dropout","bank","affine")
LAM=(1.,10.,100.)
LAGS=(0,1,2,3,6,12,24,168)
MASKS=np.array([[(m>>i)&1 for i in range(6)] for m in range(64)])
D=61
# features [bias, 4 time features, 8 oil features, 6*8 load features]
OBS=np.ones((64,D))
for i in range(6):OBS[:,13+8*i:21+8*i]=1-MASKS[:,i,None]
FLAGS=np.column_stack((np.ones(64),MASKS))
def make_gram(G,c,affine):
    S=np.zeros((D*(7 if affine else 1),)*2);v=np.zeros(len(S))
    for o,f in zip(OBS,FLAGS):
        F=np.outer(f,o).reshape(-1) if affine else o
        gg=np.tile(G,(7,7)) if affine else G
        cc=np.tile(c,7) if affine else c
        S+=gg*np.outer(F,F)/64;v+=cc*F/64
    return S,v
def toy_check():
    rng=np.random.default_rng(1301);X=rng.normal(size=(9,D));y=rng.normal(size=9)
    G=X.T@X;c=X.T@y
    for aff in (False,True):
        A,b=make_gram(G,c,aff)
        Z=np.concatenate([np.hstack([(X*o)*v for v in f]) if aff else X*o for o,f in zip(OBS,FLAGS)])
        yy=np.tile(y,64)
        assert np.allclose(A,Z.T@Z/64,rtol=1e-12,atol=1e-11)
        assert np.allclose(b,Z.T@yy/64,rtol=1e-12,atol=1e-11)
def ridge(G,c,lam):
    A=G.copy();A.flat[::len(A)+1]+=lam;A[0,0]+=1e-9-lam
    w=np.linalg.solve(A,c)
    assert np.all(np.isfinite(w))
    return w
def fits(X,y,name,lam,grams):
    G,c=grams["base"]
    W=np.zeros((64,D))
    if name=="persistence":return W
    if name=="target_only":W[:,:13]=ridge(G[:13,:13],c[:13],lam)
    elif name=="full_zero":W[:]=ridge(G,c,lam)*OBS
    elif name=="dropout":W[:]=ridge(*grams["dropout"],lam)*OBS
    elif name=="bank":
        for i,o in enumerate(OBS):
            idx=np.flatnonzero(o)
            W[i,idx]=ridge(G[np.ix_(idx,idx)],c[idx],lam)
    elif name=="affine":
        v=ridge(*grams["affine"],lam).reshape(7,D)
        W[:]=(FLAGS@v)*OBS
    else:raise ValueError(name)
    return W
def main():
    toy_check()
    srcroot=ROOT.parent/"R011-delayed-thermal-forecast"
    manifest=json.loads((srcroot/"sources.json").read_text(encoding="utf-8"))
    out=[];archive={}
    for meta in manifest:
        file=srcroot/"data"/(meta["name"]+".csv")
        raw=file.read_bytes();assert hashlib.sha256(raw).hexdigest()==meta["sha256"]
        rows=list(csv.DictReader(raw.decode().splitlines()))
        assert len(rows)==17420
        dt=[datetime.datetime.fromisoformat(row["date"]) for row in rows]
        assert all((b-a).total_seconds()==3600 for a,b in zip(dt,dt[1:]))
        v=np.array([[float(row[k]) for k in ("OT","HUFL","HULL","MUFL","MULL","LUFL","LULL")] for row in rows])
        assert np.isfinite(v).all()
        ix=np.arange(168,len(v))
        hour=np.array([dt[t].hour for t in ix]);day=np.array([dt[t].weekday() for t in ix])
        feat=np.column_stack([np.ones(len(ix)),np.sin(hour*np.pi/12),np.cos(hour*np.pi/12),np.sin(day*2*np.pi/7),np.cos(day*2*np.pi/7),*(v[ix-lag,k] for k in range(7) for lag in LAGS)])
        assert feat.shape[1]==D
        for h in (6,24):
            train=ix<8640-h;val=(ix>=8640)&(ix<11520-h);test=(ix>=11520)&(ix<len(v)-h)
            # Delta labels for valid origins only; zero outside the valid range never used.
            y=np.zeros(len(ix));good=ix<len(v)-h;y[good]=v[ix[good]+h,0]-v[ix[good],0]
            mu=feat[train].mean(0);sd=feat[train].std(0);mu[0]=0;sd[0]=1;sd[sd==0]=1
            X=(feat-mu)/sd;A=X[train];b=y[train];G=A.T@A;c=A.T@b
            grams={"base":(G,c),"dropout":make_gram(G,c,False),"affine":make_gram(G,c,True)}
            key=meta["name"]+"_"+str(h);pred=[];stats={}
            for m in NAMES:
                scores=[]
                for lam in ((1.,) if m=="persistence" else LAM):
                    W=fits(A,b,m,lam,grams);score=float(np.abs(W@X[val].T-y[val]).mean())
                    scores.append((score,lam,W))
                score,lam,W=min(scores,key=lambda z:(z[0],z[1]))
                yh=W@X[test].T;err=np.abs(yh-y[test]);pred.append(yh)
                counts={"persistence":0,"target_only":13,"full_zero":D,"dropout":D,"bank":int(OBS.sum()),"affine":7*D}
                stats[m]={"lambda":lam,"validation_mae":score,"missing_mae":float(err[1:].mean()),"clean_mae":float(err[0].mean()),"missing_p90":float(np.quantile(err[1:],.9)),"coefficients":counts[m],"by_count":[float(err[MASKS.sum(1)==i].mean()) for i in range(7)]}
            base=min(NAMES[:-2],key=lambda m:stats[m]["missing_mae"])
            s=stats["affine"];ratio=s["missing_mae"]/stats["bank"]["missing_mae"];clean=s["clean_mae"]/stats["full_zero"]["clean_mae"]
            red=1-s["missing_mae"]/stats[base]["missing_mae"]
            row={"site":meta["name"],"horizon":h,"origins":int(test.sum()),"stats":stats,"best_nonbank":base,"reduction":red,"bank_ratio":ratio,"clean_ratio":clean,"coefficient_ratio":s["coefficients"]/stats["bank"]["coefficients"]}
            out.append(row);archive[key+"_prediction_delta"]=np.stack(pred);archive[key+"_origins"]=ix[test];archive[key+"_target_delta"]=y[test]
            print(key,"reduction",round(red,5),"bank ratio",round(ratio,5),"clean ratio",round(clean,5),"coefficient ratio",round(row["coefficient_ratio"],5),flush=True)
    gate=sum(x["reduction"]>=.05 for x in out)>=3 and all(x["bank_ratio"]<=1.02 and x["clean_ratio"]<=1.02 and x["coefficient_ratio"]<=.35 for x in out)
    result={"numpy":np.__version__,"methods":list(NAMES),"mask_count":64,"case_count":len(out),"origins":sum(r["origins"] for r in out),"forecast_checks":sum(r["origins"] for r in out)*64*len(NAMES),"toy_gram_check":True,"gate_pass":bool(gate),"cases":out}
    np.savez_compressed(ROOT/"predictions.npz",**archive)
    (ROOT/"results.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print(json.dumps({k:v for k,v in result.items() if k!="cases"}),flush=True)
if __name__=="__main__":main()
