import hashlib,math,json,zipfile
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parent
NAMES=("fixed_unit","rolling_unit","rolling_fixed","rolling_dynamic","feedback_unit","feedback_fixed","feedback_dynamic")
def load():
    meta=json.loads((ROOT/"sources.json").read_text())
    raw=(ROOT/"source.zip").read_bytes()
    assert hashlib.sha256(raw).hexdigest()==meta["sha256"]
    with zipfile.ZipFile(ROOT/"source.zip") as z:lines=z.read(meta["member"]).decode("cp1252").splitlines()
    for line in lines[lines.index("@data")+1:]:
        if not line.strip():continue
        _,state,start,vals=line.split(":",3)
        assert start.endswith("00-00-00")
        v=np.array([float(x) for x in vals.split(",")])
        assert np.isfinite(v).all() and min(v)>=0
        yield state,len(v),v[:len(v)//48*48].reshape(-1,48)
def quantile(scores,alpha):
    return float(np.sort(scores)[max(1,min(len(scores),math.ceil((len(scores)+1)*(1-alpha))))-1])
def main():
    records=[];arrays={};all_roll={k:[] for k in NAMES}
    for state,raw_n,D in load():
        n=len(D);a=n//2;b=3*n//4
        norm=float(np.median(D[:a]));assert norm>0
        D=D/norm;point=np.zeros_like(D)
        for t in range(28,n):point[t]=np.median(D[[t-7,t-14,t-21,t-28]],axis=0)
        res=abs(D-point);scale=np.maximum(.01,res[28:a].mean(axis=0))
        dyn=np.ones_like(D)
        for t in range(56,n):dyn[t]=np.maximum(.01,res[t-28:t].mean(axis=0))
        assert a>56
        scales=[np.ones_like(D),np.broadcast_to(scale,D.shape),dyn]
        scores=np.stack([np.maximum(0,np.max((D-point)/s,axis=1)) for s in scales])
        ups=np.empty((7,n-b,48));qs=np.empty((7,n-b));alphas=np.empty((7,n-b))
        fixed=quantile(scores[0,a:b],.1)
        for j,name in enumerate(NAMES):
            k=0 if j==0 else (j-1)%3
            alpha=.1
            for t in range(b,n):
                q=fixed if j==0 else quantile(scores[k,max(a,t-90):t],alpha)
                upper=point[t]+q*scales[k][t]
                ups[j,t-b]=upper;qs[j,t-b]=q;alphas[j,t-b]=alpha
                if j>=4:alpha=float(np.clip(alpha+.02*(.1-float(np.any(D[t]>upper+1e-12))),.01,.3))
            misses=D[b:]>ups[j]+1e-12;covered=~np.any(misses,axis=1)
            rolling=np.convolve(covered,np.ones(90),mode="valid")/90
            all_roll[name].extend(rolling.tolist())
            records.append({"state":state,"method":name,"days":len(covered),"joint_coverage":float(covered.mean()),"hourly_coverage":float((~misses).mean()),"rolling_p10":float(np.quantile(rolling,.1)),"margin":float((ups[j]-point[b:]).mean()),"positive_exceedance":float(np.maximum(D[b:]-ups[j],0).mean()),"mean_upper":float(ups[j].mean())})
        for key,v in (("upper",ups),("truth",D[b:]),("q",qs),("alpha",alphas),("point",point[b:]),("meta",np.array([raw_n,n,a,b,norm]))):arrays[state+"_"+key]=v
        print(state,"days",n,"test",n-b,flush=True)
    assert len(records)==35
    summary={}
    for name in NAMES:
        rr=[r for r in records if r["method"]==name];n=sum(r["days"] for r in rr)
        s={key:sum(r[key]*r["days"] for r in rr)/n for key in ("joint_coverage","hourly_coverage","margin","positive_exceedance","mean_upper")}
        s["worst_state"]=min(r["joint_coverage"] for r in rr)
        s["rolling_p10"]=float(np.quantile(all_roll[name],.1));s["eligible"]=bool(s["joint_coverage"]>=.895 and s["worst_state"]>=.88 and s["rolling_p10"]>=.80)
        summary[name]=s
    best=min((k for k in NAMES[:-1] if summary[k]["eligible"]),key=lambda k:summary[k]["margin"],default=None)
    reduction=1-summary[NAMES[-1]]["margin"]/summary[best]["margin"] if best and summary[best]["margin"]>0 else None
    out={"methods":list(NAMES),"state_count":5,"test_days":sum(r["days"] for r in records if r["method"]==NAMES[0]),"method_day_checks":sum(r["days"] for r in records),"summary":summary,"state_metrics":records,"best_eligible_baseline":best,"margin_reduction":reduction,"gate_pass":bool(summary[NAMES[-1]]["eligible"] and reduction is not None and reduction>=.05),"numpy":np.__version__}
    out["half_hour_checks"]=out["method_day_checks"]*48
    np.savez_compressed(ROOT/"envelopes.npz",**arrays)
    (ROOT/"results.json").open("x",encoding="utf-8").write(json.dumps(out,indent=2,allow_nan=False)+"\n")
    print(json.dumps({k:v for k,v in out.items() if k!="state_metrics"},indent=2))
if __name__=="__main__":main()
