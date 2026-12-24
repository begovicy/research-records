"""R002 fixed-protocol, chronological partial-observation replay."""
import csv,datetime as dt,hashlib,json,zipfile
from pathlib import Path
import numpy as np

ROOT=Path(__file__).parent
SHA="d1b9261c54132f04c374f762f1e5e512af19f95c95fd6bfa1e8ac7e927e3b0b8"
N=12
LAG=48
TRAIN=17520
HOURS=35064
METHODS=("round_robin","random","occupancy","occupancy_age","new_episode","new_short")
BUDGETS=(2,3,6)

def load():
    p=ROOT/"source.zip"
    assert hashlib.sha256(p.read_bytes()).hexdigest()==SHA
    start=dt.datetime(2013,3,1)
    cols=[];names=[]
    with zipfile.ZipFile(p) as z:
        for member in sorted(z.namelist()):
            if not member.endswith(".csv"):continue
            with z.open(member) as f:
                import io
                rr=csv.DictReader(io.TextIOWrapper(f,encoding="utf-8-sig",newline=""))
                a=[];station=None
                for i,row in enumerate(rr):
                    d=dt.datetime(*(int(row[k]) for k in ("year","month","day","hour")))
                    assert d==start+dt.timedelta(hours=i)
                    station=station or row["station"]
                    assert row["station"]==station
                    a.append(float(row["PM2.5"]) if row["PM2.5"]!="NA" else np.nan)
                assert len(a)==HOURS
                cols.append(a);names.append(station)
    assert len(cols)==N and len(set(names))==N
    return np.array(cols,dtype=float).T,names

def states(values,threshold):
    return np.where(np.isfinite(values),(values>=threshold).astype(int),-1)

def episodes(s):
    """Only complete runs bracketed by known lows within this split."""
    ids=np.full(s.shape,-1,dtype=np.int32);start=np.full(s.shape,-1,dtype=np.int32)
    short=np.zeros(s.shape,dtype=bool);records=[]
    for j in range(N):
        t=0
        while t<len(s):
            if s[t,j]!=1:t+=1;continue
            a=t
            while t<len(s) and s[t,j]==1:t+=1
            if a>0 and t<len(s) and s[a-1,j]==0 and s[t,j]==0:
                k=len(records);ids[a:t,j]=k;start[a:t,j]=a
                short[a:t,j]=t-a<=3
                records.append({"station":j,"start":a,"end":t,"short":t-a<=3})
    return ids,start,short,records

def fit(s,ids,starts,short):
    """Estimate causal conditional probabilities using train-only labels."""
    tbl=np.zeros((3,N,4,LAG,2));prior=np.zeros((3,N,4))
    for j in range(N):
        for h in range(4):
            ts=np.flatnonzero((np.arange(len(s))%24//6==h)&(s[:,j]>=0))
            assert len(ts)>0
            occupied=s[ts,j]==1;event=ids[ts,j]>=0
            prior[:,j,h]=[occupied.mean(),event.mean(),short[ts,j].mean()]
            for age in range(1,LAG+1):
                t=ts[ts>=age]
                before=s[t-age,j]
                for v in (0,1):
                    k=t[before==v];cnt=len(k)
                    new=(ids[k,j]>=0)&(starts[k,j]>k-age)
                    hits=np.array([(s[k,j]==1).sum(),new.sum(),(new&short[k,j]).sum()])
                    tbl[:,j,h,age-1,v]=(hits+20*prior[:,j,h])/(cnt+20)
    return tbl,prior

def schedule(s,k,method,tbl,prior,seed=101):
    """The selection is computed before accessing the current hour's values."""
    selected=np.zeros(s.shape,dtype=bool)
    last=np.full(N,-1,dtype=int);laststate=np.full(N,-1,dtype=int)
    rng=np.random.default_rng(seed)
    ix=np.arange(N)
    target={"occupancy":0,"occupancy_age":0,"new_episode":1,"new_short":2}
    for t in range(len(s)):
        if method=="round_robin":
            choose=(t*k+np.arange(k))%N
        elif method=="random":choose=rng.choice(N,k,replace=False)
        else:
            h=t%24//6;age=t-last;which=target[method]
            score=prior[which,:,h].copy()
            known=(last>=0)&(age<=LAG)
            a=ix[known]
            score[a]=tbl[which,a,h,age[a]-1,laststate[a]]
            if method=="occupancy_age":score+=.25*np.minimum(np.where(last<0,24,age)/24,1)
            tie=(ix-t)%N
            choose=np.lexsort((tie,-score))[:k]
        selected[t,choose]=True
        valid=choose[s[t,choose]>=0]
        last[valid]=t;laststate[valid]=s[t,valid]
    assert np.all(selected.sum(axis=1)==k)
    return selected

def score(selected,s,records,names):
    hits=[];shortdelay=[]
    for e in records:
        seen=np.flatnonzero(selected[e["start"]:e["end"],e["station"]])
        hits.append(bool(len(seen)))
        if e["short"] and len(seen):shortdelay.append(int(seen[0]))
    hits=np.array(hits,dtype=bool)
    short=np.array([e["short"] for e in records])
    station=np.array([e["station"] for e in records])
    year=np.array([e["start"]>=8760 for e in records],dtype=int)
    def rec(mask):
        n=int(mask.sum());return float(hits[mask].mean()) if n else None
    return {"short_recall":rec(short),"all_recall":float(hits.mean()),
        "short_detected":int((hits&short).sum()),"all_detected":int(hits.sum()),
        "short_median_delay":float(np.median(shortdelay)) if shortdelay else None,
        "short_recall_by_year":[rec(short&(year==i)) for i in (0,1)],
        "short_recall_by_station":{n:rec(short&(station==j)) for j,n in enumerate(names)},
        "attempts":int(selected.sum()),"valid_observations":int((selected&(s>=0)).sum())}

def average(rr):
    def avg(vals):
        v=vals[0]
        if isinstance(v,dict):return {k:avg([x[k] for x in vals]) for k in v}
        if isinstance(v,list):return [avg([x[i] for x in vals]) for i in range(len(v))]
        return float(np.mean(vals)) if v is not None else None
    return avg(rr)

def main():
    values,names=load()
    thresholds=np.nanquantile(values[:TRAIN],.9,axis=0)
    tr=states(values[:TRAIN],thresholds);te=states(values[TRAIN:],thresholds)
    ids,starts,short,train_records=episodes(tr)
    _,_,_,test_records=episodes(te)
    tbl,prior=fit(tr,ids,starts,short)
    result={};masks={}
    for k in BUDGETS:
        result[str(k)]={}
        for method in METHODS:
            seeds=range(101,106) if method=="random" else (101,)
            rr=[]
            for seed in seeds:
                mask=schedule(te,k,method,tbl,prior,seed)
                rr.append(score(mask,te,test_records,names))
                masks[f"k{k}_{method}_{seed}"]=np.packbits(mask,axis=0)
            result[str(k)][method]={"mean":average(rr),"runs":rr}
            print(k,method,round(result[str(k)][method]["mean"]["short_recall"],4),flush=True)
    primary=result["3"];cand=primary["new_short"]["mean"]
    baseline=max((m for m in METHODS if m!="new_short"),key=lambda m:primary[m]["mean"]["short_recall"])
    base=primary[baseline]["mean"]
    improvement=cand["short_recall"]/base["short_recall"]-1
    # Year-specific comparison against the strongest baseline for that year.
    year_pass=all(cand["short_recall_by_year"][i]>max(primary[m]["mean"]["short_recall_by_year"][i] for m in METHODS if m!="new_short") for i in (0,1))
    gate=improvement>=.15 and cand["all_recall"]>=base["all_recall"]-.05 and year_pass
    out={"sha256":SHA,"numpy":np.__version__,"stations":names,"raw_station_hours":int(values.size),"missing_pm25":int(np.isnan(values).sum()),
         "train_hours":TRAIN,"test_hours":len(te),"thresholds":thresholds.tolist(),"train_episodes":len(train_records),
         "test_episodes":len(test_records),"test_short_episodes":sum(e["short"] for e in test_records),
         "test_short_episodes_by_year":[sum(e["short"] and (e["start"]>=8760)==bool(i) for e in test_records) for i in (0,1)],
         "results":result,"primary_baseline":baseline,"relative_short_improvement":improvement,"all_recall_difference":cand["all_recall"]-base["all_recall"],
         "year_pass":year_pass,"gate_pass":gate}
    np.savez_compressed(ROOT/"selection_masks.npz",**masks)
    (ROOT/"results.json").write_text(json.dumps(out,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print(json.dumps({x:out[x] for x in ("test_episodes","test_short_episodes","primary_baseline","relative_short_improvement","all_recall_difference","year_pass","gate_pass")},indent=2),flush=True)
if __name__=="__main__":main()
