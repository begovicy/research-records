import csv,json,hashlib,datetime as dt
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parent
METHODS=("none","fixed","point","median","reserve","oracle")
def load():
    m=json.loads((ROOT/"sources.json").read_text())
    f=ROOT/"source.csv";assert hashlib.sha256(f.read_bytes()).hexdigest()==m["sha256"]
    rows=list(csv.DictReader(f.open(encoding="utf-8-sig")))
    times=[dt.datetime.fromisoformat(r["utc_timestamp"].replace("Z","+00:00")) for r in rows]
    assert all((b-a).total_seconds()==3600 for a,b in zip(times,times[1:]))
    for c in m["import_columns"]:
        v=np.array([float(r[c]) if r[c] else np.nan for r in rows])
        bad=np.array([c in r.get("interpolated","") for r in rows])
        d=np.diff(v);d[bad[:-1]|bad[1:]]=np.nan
        days=[];dates=[]
        for i in range(0,len(rows)-24):
            if times[i].hour!=0:continue
            x=d[i:i+24]
            if len(x)==24 and np.isfinite(x).all() and (x>=0).all():
                days.append(x);dates.append(times[i].date().isoformat())
        yield c,np.array(days),dates
def floor(v,e,p):
    v=np.atleast_2d(v)
    s=np.sort(v,axis=1)[:,::-1]
    return np.maximum(np.maximum(0,s[:,0]-p),np.max((np.cumsum(s,axis=1)-e)/np.arange(1,s.shape[1]+1),axis=1))
def simulate(x,h,e,p,method,fixed=0):
    left=e;peak=0.;out=[];actions=[]
    oracle=float(floor(x,e,p)[0]) if method=="oracle" else None
    for t,current in enumerate(x):
        if method=="none":target=current
        elif method=="oracle":target=oracle
        elif method=="fixed":target=fixed
        else:
            future=h[:,t+1:]
            if method=="point":future=np.median(future,axis=0,keepdims=True) if t<23 else np.zeros((1,0))
            v=np.concatenate((np.full((len(future),1),current),future),axis=1)
            q=.75 if method=="reserve" else .5
            target=float(np.quantile(floor(v,left,p),q))
        target=max(target,peak)
        action=min(p,left,max(0,current-target));left-=action
        residual=current-action;peak=max(peak,residual)
        out.append(residual);actions.append(action)
    return np.array(out),np.array(actions)
def main():
    records=[];trajectories=[];sites=[];prefix=False
    for site,D,dates in load():
        if len(D)<180:print(site,"ineligible",len(D),flush=True);continue
        cut=int(.6*len(D));train=D[:cut];P=float(.5*np.quantile(train.max(axis=1),.9));E=2*P
        assert P>0
        candidates=np.quantile(train.max(axis=1),[.35,.5,.65,.8,.9])
        def trainloss(f):
            return np.mean([simulate(x,train[:1],E,P,"fixed",f)[0].max() for x in train])
        fixed=float(min(candidates,key=trainloss))
        start=len(records)
        for i in range(cut,len(D)):
            x=D[i];h=D[max(0,i-14):i]
            for m in METHODS:
                y,a=simulate(x,h,E,P,m,fixed)
                assert np.all(a>=-1e-10) and np.all(a<=P+1e-10) and a.sum()<=E+1e-10
                assert np.all(y>=-1e-10) and np.allclose(y+a,x,atol=1e-12)
                if m=="oracle":assert abs(y.max()-floor(x,E,P)[0])<1e-8
                else:assert y.max()+1e-8>=floor(x,E,P)[0]
                if not prefix and m=="reserve":
                    z=x.copy();z[12:]+=10
                    y2,a2=simulate(z,h,E,P,m,fixed)
                    assert np.array_equal(a[:12],a2[:12]);prefix=True
                records.append({"site":site,"day":dates[i],"method":m,"peak":float(y.max()),"energy":float(a.sum())})
                trajectories.append(np.stack([x,y,a]))
        stats={}
        for m in METHODS:
            rr=[r for r in records[start:] if r["method"]==m]
            stats[m]={"mean_peak":float(np.mean([r["peak"] for r in rr])),"p95_peak":float(np.quantile([r["peak"] for r in rr],.95)),"mean_energy":float(np.mean([r["energy"] for r in rr]))}
        best=min(("fixed","point","median"),key=lambda m:stats[m]["mean_peak"])
        improvement=1-stats["reserve"]["mean_peak"]/stats[best]["mean_peak"]
        sites.append({"site":site,"eligible_days":len(D),"train_days":cut,"test_days":len(D)-cut,"power_kw":P,"energy_kwh":E,"fixed_threshold":fixed,"stats":stats,"best_baseline":best,"reduction":improvement})
        print(site,len(D),len(D)-cut,best,round(improvement,4),flush=True)
    assert len(sites)>=4
    gate=sum(x["reduction"]>=.05 for x in sites)>=4 and all(x["reduction"]>=-.02 for x in sites)
    np.savez_compressed(ROOT/"trajectories.npz",values=np.array(trajectories))
    r={"sites":sites,"days":sum(x["test_days"] for x in sites),"records":len(records),"prefix_check":prefix,"gate_pass":bool(gate),"rows":records}
    (ROOT/"results.json").write_text(json.dumps(r,indent=2,allow_nan=False)+"\n")
    print(json.dumps({k:v for k,v in r.items() if k!="rows"},indent=2),flush=True)
if __name__=="__main__":main()
