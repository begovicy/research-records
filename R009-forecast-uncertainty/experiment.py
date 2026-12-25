import bisect,csv,io,zipfile,hashlib,json,math
from collections import deque
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parent
M=("fixed","rolling_raw","rolling_norm","rolling_group","aci_station","aci_group","shrink_aci")
START=8760;TEST=17520;W=336
SHA="d1b9261c54132f04c374f762f1e5e512af19f95c95fd6bfa1e8ac7e927e3b0b8"
class Buffer:
    def __init__(self):self.q=deque();self.s=[]
    def add(self,t,x):
        self.q.append((t,x));bisect.insort(self.s,x)
    def expire(self,t):
        while self.q and self.q[0][0]<t-W:
            _,x=self.q.popleft();self.s.pop(bisect.bisect_left(self.s,x))
    def quant(self,a):
        n=len(self.s)
        return self.s[min(n-1,max(0,math.ceil((n+1)*(1-a))-1))]
    def __len__(self):return len(self.s)
def load():
    p=ROOT.parent/"R002-episodic-monitoring/source.zip"
    if not p.exists():p=ROOT.parent/"R002/source.zip"
    assert hashlib.sha256(p.read_bytes()).hexdigest()==SHA
    with zipfile.ZipFile(p) as z:
        for name in sorted(x for x in z.namelist() if x.endswith(".csv")):
            rows=list(csv.DictReader(io.StringIO(z.read(name).decode())))
            assert len(rows)==35064 and all(int(r["No"])==i+1 for i,r in enumerate(rows))
            y=np.array([float(r["PM2.5"]) if r["PM2.5"]!="NA" else np.nan for r in rows])
            assert np.all(y[np.isfinite(y)]>=0)
            season=np.array([int(r["month"])%12//3 for r in rows])
            yield rows[0]["station"],y,season
def quant(x,a):
    x=np.sort(x)
    return float(x[min(len(x)-1,math.ceil((len(x)+1)*(1-a))-1)])
def replay(y,stop=None):
    # Only the first year defines strata and fixed calibration.
    cut=np.quantile(y[:START][np.isfinite(y[:START])],[1/3,2/3])
    valid=np.isfinite(y[1:START])&np.isfinite(y[:START-1])
    fixed=quant(np.abs(y[1:START][valid]-y[:START-1][valid]),.1)
    raw=Buffer();norm=Buffer();groups=[Buffer() for _ in range(3)]
    a_station=.1;a_group=np.full(3,.1);a_shrink=np.full(3,.1)
    idx=[];out=[];reg=[]
    for t in range(START-W,stop if stop is not None else len(y)):
        for buf in (raw,norm,*groups):buf.expire(t)
        last=y[t-1]
        if not np.isfinite(last):continue
        g=int(np.searchsorted(cut,last,side="right"));scale=1+math.sqrt(last)
        if t>=START and len(raw):
            r90=raw.quant(.1)
            nq=norm.quant(.1)
            b=groups[g];n=len(b)
            g90=b.quant(.1) if n>=20 else nq
            sq=norm.quant(a_station)
            gq=b.quant(a_group[g]) if n>=20 else norm.quant(a_group[g])
            gsh=b.quant(a_shrink[g]) if n else norm.quant(a_shrink[g])
            w=n/(n+80)
            sh=w*gsh+(1-w)*norm.quant(a_shrink[g])
            rad=np.array([fixed,r90,nq*scale,g90*scale,sq*scale,gq*scale,sh*scale])
        else:rad=np.full(len(M),fixed)
        # Issue interval before accessing target; do not update on missing label.
        lo=np.maximum(0,last-rad);hi=last+rad
        if not np.isfinite(y[t]):continue
        target=y[t];err=abs(target-last);e=err/scale
        miss=(target<lo)|(target>hi)
        if t>=START:
            a_station=float(np.clip(a_station+.01*(.1-miss[4]),.005,.3))
            a_group[g]=np.clip(a_group[g]+.01*(.1-miss[5]),.005,.3)
            a_shrink[g]=np.clip(a_shrink[g]+.01*(.1-miss[6]),.005,.3)
        if t>=TEST:
            idx.append(t);reg.append(g);out.append(np.stack([lo,hi],axis=1))
        raw.add(t,err);norm.add(t,e);groups[g].add(t,e)
    return np.array(idx),np.array(reg),np.array(out)
def main():
    chunks=[];names=[];audit=False
    for s,y,seas in load():
        idx,reg,bounds=replay(y)
        if not audit:
            cut=TEST+500
            i0,g0,b0=replay(y,cut);valid=idx<cut
            assert np.array_equal(i0,idx[valid]) and np.array_equal(g0,reg[valid]) and np.array_equal(b0,bounds[valid])
            audit=True
        names.append(s)
        chunks.append((np.full(len(idx),len(names)-1),idx,reg,seas[idx],y[idx],bounds))
        print(s,len(idx),flush=True)
    site,t,reg,season,y,bounds=(np.concatenate([x[i] for x in chunks]) for i in range(6))
    lo,hi=bounds[:,:,0],bounds[:,:,1]
    hits=(y[:,None]>=lo)&(y[:,None]<=hi)
    width=hi-lo;score=width+20*(np.maximum(lo-y[:,None],0)+np.maximum(y[:,None]-hi,0))
    group=site*12+season*3+reg
    groups=[g for g in np.unique(group) if np.sum(group==g)>=100]
    stats={}
    for j,m in enumerate(M):
        cov=float(hits[:,j].mean());c=[float(hits[group==g,j].mean()) for g in groups]
        tenth=float(np.quantile(c,.1))
        stats[m]={"coverage":cov,"mean_width":float(width[:,j].mean()),"mean_score":float(score[:,j].mean()),"group_p10":tenth,"group_min":min(c),"eligible":cov>=.89 and tenth>=.85,
                  "year_coverage":[float(hits[(t>=TEST+8760*i)&(t<TEST+8760*(i+1)+24*(i==1)),j].mean()) for i in (0,1)],
                  "regime_coverage":[float(hits[reg==g,j].mean()) for g in range(3)]}
    valid=[m for m in M[:-1] if stats[m]["eligible"]]
    best=min(valid,key=lambda m:stats[m]["mean_score"]) if valid else None
    improvement=1-stats[M[-1]]["mean_score"]/stats[best]["mean_score"] if best else None
    gate=bool(best and stats[M[-1]]["eligible"] and improvement>=.05)
    np.savez_compressed(ROOT/"intervals.npz",site=site,t=t,regime=reg,season=season,target=y,bounds=bounds)
    result={"source_sha256":SHA,"numpy":np.__version__,"sites":names,"predictions":len(y),"method_count":len(M),"evaluated_groups":len(groups),"prefix_invariance":audit,"stats":stats,"best_eligible_baseline":best,"score_reduction":improvement,"gate_pass":gate}
    (ROOT/"results.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print(json.dumps(result,indent=2),flush=True)
if __name__=="__main__":main()
