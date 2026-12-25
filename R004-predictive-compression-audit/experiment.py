import sys,json,zlib
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/"R003-adjoint-precision"))
from experiment import N,T,K,P,GRID,FAMILIES,problem,sensors,forward,adjoints,gradient,step,encode,decode,promote_greedy
SEED=2026122504
METHODS=("signed_greedy","sensitivity_norm","uniform_mixed","uniform10","predict_copy","predict_physics")

def quant(v,bits):
    m=2**(bits-1)-1
    s=float(np.max(np.abs(v))/m)
    if not s:s=1.
    q=np.rint(v/s).clip(-m,m).astype(np.int64)
    return q,s

def pack(q,bits):
    if bits==8:return q.astype("i1").tobytes()
    if bits==16:return q.astype("<i2").tobytes()
    u=(q+(1<<(bits-1))).astype(np.uint16)
    b=((u[:,None]>>np.arange(bits))&1).astype(np.uint8)
    return np.packbits(b.ravel(),bitorder="little").tobytes()

def unpack(raw,bits):
    if bits==8:return np.frombuffer(raw,dtype="i1").astype(np.int64)
    if bits==16:return np.frombuffer(raw,dtype="<i2").astype(np.int64)
    b=np.unpackbits(np.frombuffer(raw,dtype=np.uint8),bitorder="little").reshape(N,bits)
    return b.astype(np.int64)@(1<<np.arange(bits))-(1<<(bits-1))

def prediction(prev,k,mode,t):
    if t%4==0 or mode=="absolute":return np.zeros(N)
    return prev if mode=="copy" else step(prev,k)

def serialize(x,k,bits,mode,mask_header=False):
    data=bytearray(np.packbits(bits==16).tobytes() if mask_header else b"")
    prev=np.zeros(N);expected=[]
    for t,b in enumerate(bits):
        pred=prediction(prev,k,mode,t)
        q,s=quant(x[t]-pred,int(b))
        raw=pack(q,int(b));assert np.array_equal(unpack(raw,int(b)),q)
        data.extend(np.asarray([s],dtype="<f8").tobytes());data.extend(raw)
        prev=pred+s*q;expected.append(prev.copy())
    return bytes(data),np.array(expected)

def deserialize(data,k,bits,mode,mask_header=False):
    off=0
    if mask_header:
        bits=np.where(np.unpackbits(np.frombuffer(data[:T//8],dtype=np.uint8)),16,8)
        off=T//8
    prev=np.zeros(N);out=[]
    for t,b in enumerate(bits):
        s=np.frombuffer(data[off:off+8],dtype="<f8")[0];off+=8
        n=N*int(b)//8
        q=unpack(data[off:off+n],int(b));off+=n
        prev=prediction(prev,k,mode,t)+s*q
        out.append(prev.copy())
    assert off==len(data)
    return np.array(out)

def main():
    rng=np.random.default_rng(SEED);rows=[]
    for fam in FAMILIES:
        for j in range(24):
            x,k=problem(rng,fam)
            cal=sensors(np.arange(P)*N/P,np.full(P,3.))
            hold=sensors((np.arange(P)*N/P+rng.uniform(.5,7.5,P))%N,rng.uniform(1,8,P))
            tr,_=forward(x,k);a,h=adjoints(cal,k),adjoints(hold,k)
            g=gradient(tr,h);den=np.linalg.norm(g);assert den>1e-14
            q8,s8=encode(tr,8);q16,s16=encode(tr,16)
            x8,x16=decode(q8,s8),decode(q16,s16)
            corr=x8-x16
            d=a*(np.roll(corr,-1,axis=-1)-corr)[:,None,:]
            mask=promote_greedy(gradient(x8-tr,a),d)
            normmask=np.zeros(T,dtype=bool)
            normmask[np.argsort(-np.linalg.norm(d.reshape(T,-1),axis=1),kind="stable")[:K]]=True
            uniform=np.where(np.arange(T)%4==0,16,8)
            methods={"signed_greedy":(np.where(mask,16,8),"absolute",True),
                     "sensitivity_norm":(np.where(normmask,16,8),"absolute",True),
                     "uniform_mixed":(uniform,"absolute",False),
                     "uniform10":(np.full(T,10),"absolute",False),
                     "predict_copy":(uniform,"copy",False),
                     "predict_physics":(uniform,"physics",False)}
            row={"family":fam,"case":j}
            for m,(bits,mode,head) in methods.items():
                raw,expected=serialize(tr,k,bits,mode,head)
                rec=deserialize(raw,k,bits,mode,head)
                assert np.array_equal(rec,expected)
                assert len(raw)==(26900 if head else 26880)
                row[m]={"error":float(np.linalg.norm(gradient(rec,h)-g)/den),
                        "bytes":len(raw),"zlib_bytes":len(zlib.compress(raw,9))}
            replay,_=forward(x.copy(),k.copy())
            assert np.array_equal(replay,tr)
            row["exact_replay"]={"error":0.,"initial_state_bytes":x.nbytes}
            rows.append(row)
        print("verified",fam,24,flush=True)
    stats={}
    for fam in FAMILIES:
        rr=[r for r in rows if r["family"]==fam];st={}
        for m in METHODS:
            v=[r[m]["error"] for r in rr]
            st[m]={"median":float(np.median(v)),"p90":float(np.quantile(v,.9)),
                   "payload":rr[0][m]["bytes"],"median_zlib_bytes":float(np.median([r[m]["zlib_bytes"] for r in rr]))}
        best=min(METHODS[1:],key=lambda m:st[m]["median"])
        tail=min(METHODS[1:],key=lambda m:st[m]["p90"])
        st["best_median_baseline"]=best;st["best_tail_baseline"]=tail
        st["median_reduction"]=1-st["signed_greedy"]["median"]/st[best]["median"]
        st["p90_ratio"]=st["signed_greedy"]["p90"]/st[tail]["p90"]
        stats[fam]=st
    gate=sum(s["median_reduction"]>=.2 for s in stats.values())>=2 and all(s["p90_ratio"]<=1.1 for s in stats.values())
    result={"seed":SEED,"cases":len(rows),"stream_roundtrips":len(rows)*len(METHODS),"exact_replays":len(rows),
            "numpy":np.__version__,"stats":stats,"gate_pass":gate,"rows":rows}
    (ROOT/"results.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print(json.dumps({k:v for k,v in result.items() if k!="rows"},indent=2))
if __name__=="__main__":main()
