import csv,io,zipfile,hashlib,json
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parent
SEED=2026122508
D=384;B=12
COLS=("PM2.5","PM10","SO2","NO2","CO","O3")
METHODS=("global4","global5","block4")
GUARD=1e-12

def data():
    path=ROOT.parent/"R002-episodic-monitoring"/"source.zip"
    if not path.exists():path=ROOT.parent/"R002"/"source.zip"
    assert hashlib.sha256(path.read_bytes()).hexdigest()=="d1b9261c54132f04c374f762f1e5e512af19f95c95fd6bfa1e8ac7e927e3b0b8"
    train=[];test=[]
    with zipfile.ZipFile(path) as z:
        for name in sorted(n for n in z.namelist() if n.endswith(".csv")):
            rows=list(csv.DictReader(io.StringIO(z.read(name).decode("utf-8"))))
            assert len(rows)==35064 and [int(r["No"]) for r in rows]==list(range(1,35065))
            a=np.array([[float(r[c]) if r[c]!="NA" else np.nan for c in COLS] for r in rows])
            train.append(a[:17520]);test.append(a[17520:])
    assert len(train)==12
    v=np.concatenate(train);mu=np.nanmean(v,axis=0);sd=np.nanstd(v,axis=0)
    def windows(parts):
        out=[]
        for a in parts:
            a=(a-mu)/sd
            w=np.lib.stride_tricks.sliding_window_view(a,64,axis=0)[::8]
            w=w.reshape(-1,D)
            w=w[np.isfinite(w).all(axis=1)]
            norm=np.linalg.norm(w,axis=1);good=norm>0
            out.append(w[good]/norm[good,None])
        return np.concatenate(out)
    X,Q=windows(train),windows(test)
    rng=np.random.default_rng(SEED)
    print("Eligible windows",len(X),len(Q),flush=True)
    assert len(X)>=7680 and len(Q)>=256
    return X[rng.choice(len(X),7680,replace=False)],Q[rng.choice(len(Q),256,replace=False)],len(X),len(Q)

def pack(c,bits):
    u=(c+2**(bits-1)).astype(np.uint8)
    return np.packbits(((u[:,:,None]>>np.arange(bits))&1).astype(np.uint8).reshape(len(c),-1),axis=1,bitorder="little")
def unpack(p,bits):
    a=np.unpackbits(p,axis=1,bitorder="little").reshape(len(p),D,bits)
    return (a.astype(np.int16)@(1<<np.arange(bits))-2**(bits-1)).astype(np.int8)
def encode(X,bits,block):
    m=2**(bits-1)-1;scale=np.max(np.abs(X),axis=1)/m
    assert (scale>0).all()
    c=np.rint(X/scale[:,None]).clip(-m,m).astype(np.int8)
    p=pack(c,bits);assert np.array_equal(c,unpack(p,bits))
    # Stored representation reconstructed from packed codes and FP64 scale.
    R=unpack(p,bits).astype(np.float64)*scale[:,None]
    e=X-R
    norm=np.linalg.norm(e.reshape(len(X),B if block else 1,-1),axis=-1)
    upper=np.nextafter(norm.astype(np.float32),np.float32(np.inf))
    assert (upper.astype(float)>=norm).all()
    payload=p.shape[1]+8+upper.shape[1]*4
    return R,scale,upper.astype(float),payload

def top(scores,ids,k):
    return ids[np.lexsort((ids,-scores))[:k]]

def main():
    X,Q,ntrain,ntest=data();ids=np.arange(len(X));exact=Q@X.T
    records={};rows=[]
    for method,bits,blocks in [("global4",4,False),("global5",5,False),("block4",4,True)]:
        R,scale,E,payload=encode(X,bits,blocks)
        approx=Q@R.T
        qnorm=np.linalg.norm(Q.reshape(len(Q),B if blocks else 1,-1),axis=-1)
        bound=np.minimum(qnorm@E.T, np.sum(abs(Q),axis=1)[:,None]*scale[None,:]*.5)+GUARD
        assert np.all(np.abs(exact-approx)<=bound)
        low=approx-bound;up=approx+bound
        records[method]={"payload":payload,"max_interval_violation":float(np.max(np.maximum(np.abs(exact-approx)-bound,0))),"pair_checks":int(exact.size)}
        for qi,q in enumerate(Q):
            for k in (10,100):
                ref=top(exact[qi],ids,k)
                threshold=np.partition(low[qi],-k)[-k]
                sel=ids[up[qi]>=threshold]
                scores=X[sel]@q
                found=top(scores,sel,k)
                assert np.array_equal(found,ref),(method,qi,k)
                # Analytical stopping count for descending upper-bound order:
                # every true top-k row is above its exact kth score.
                kth=exact[qi,ref[-1]]
                ideal=int(np.sum(up[qi]>=kth))
                assert ideal<=len(sel)
                row={"method":method,"query":qi,"k":k,"reads":int(len(sel)),"ideal_upper_order_reads":ideal}
                for mult in (2,5):
                    sub=top(approx[qi],ids,k*mult)
                    rerank=top(X[sub]@q,sub,k)
                    row[f"approx_{mult}k_recall"]=len(set(ref)&set(rerank))/k
                rows.append(row)
        print(method,"payload",payload,"verified",flush=True)
    assert [records[m]["payload"] for m in METHODS]==[204,252,248]
    stats={}
    for k in (10,100):
        s={}
        for m in METHODS:
            a=[r for r in rows if r["method"]==m and r["k"]==k]
            v=np.array([r["reads"] for r in a])
            s[m]={"median_reads":float(np.median(v)),"p90_reads":float(np.quantile(v,.9)),"median_ideal_reads":float(np.median([r["ideal_upper_order_reads"] for r in a])),"mean_2k_recall":float(np.mean([r["approx_2k_recall"] for r in a])),"mean_5k_recall":float(np.mean([r["approx_5k_recall"] for r in a]))}
        s["candidate_reduction"]=1-s["block4"]["median_reads"]/s["global5"]["median_reads"]
        stats[str(k)]=s
    gate=all(s["candidate_reduction"]>=.2 for s in stats.values())
    result={"seed":SEED,"numpy":np.__version__,"eligible_train":ntrain,"eligible_test":ntest,"database":len(X),"queries":len(Q),"dimension":D,"index":records,"ranking_checks":len(rows),"stats":stats,"gate_pass":gate,"rows":rows}
    (ROOT/"results.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print(json.dumps({k:v for k,v in result.items() if k!="rows"},indent=2),flush=True)
if __name__=="__main__":main()
