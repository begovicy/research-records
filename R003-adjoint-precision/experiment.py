"""R003: fixed-protocol, signed adjoint-error interactions on a discrete heat model."""
import json
import os
from pathlib import Path
import numpy as np
ROOT=Path(__file__).parent
N,T,K,P=128,160,40,16
DT=.15
SEED=2026122503
FAMILIES=("smooth","localized","multiscale")
METHODS=("uniform","random","state_norm","sensitivity_norm","signed_greedy")
GRID=np.arange(N)

def step(x,k):
    flux=k*(np.roll(x,-1,axis=-1)-x)
    return x+DT*(flux-np.roll(flux,1,axis=-1))

def forward(x,k):
    out=np.empty((T,N))
    for t in range(T):
        out[t]=x;x=step(x,k)
    return out,x

def adjoints(sensors,k):
    # The discretized spatial operator is symmetric.
    lam=sensors.copy();out=np.empty((T,len(sensors),N))
    for t in range(T-1,-1,-1):
        out[t]=DT*(lam-np.roll(lam,-1,axis=-1));lam=step(lam,k)
    return out

def gradient(x,adj):
    return np.einsum("tpn,tn->pn",adj,np.roll(x,-1,axis=-1)-x)

def encode(x,bits):
    m=2**(bits-1)-1
    scale=np.max(abs(x),axis=1)/m
    scale=np.where(scale==0,1.,scale)
    q=np.rint(x/scale[:,None]).clip(-m,m).astype(np.int8 if bits==8 else np.int16)
    return q,scale

def decode(q,s):
    return q.astype(np.float64)*s[:,None]

def sensors(centers,widths):
    delta=(GRID[None,:]-np.asarray(centers)[:,None]+N/2)%N-N/2
    v=np.exp(-.5*(delta/np.asarray(widths)[:,None])**2)
    return v/np.linalg.norm(v,axis=1,keepdims=True)

def problem(rng,family):
    k=rng.uniform(.2,1.4,N)
    if family=="smooth":
        x=sum(rng.normal()*np.sin(2*np.pi*j*GRID/N+rng.uniform(0,6.28)) for j in (1,2,3))
    elif family=="localized":
        x=(rng.normal(size=(1,4))@sensors(rng.uniform(0,N,4),rng.uniform(2,12,4)))[0]
    else:
        x=sum(rng.normal()/np.sqrt(j)*np.sin(2*np.pi*j*GRID/N+rng.uniform(0,6.28)) for j in (1,3,7,13,23,41))
    x=x/np.linalg.norm(x)
    return x,k

def check_fd():
    rng=np.random.default_rng(77)
    x,k=problem(rng,"multiscale")
    s=sensors([17.3],[4.1])
    traj,final=forward(x,k)
    g=gradient(traj,adjoints(s,k))[0]
    ref=[];fd=[]
    for j in rng.choice(N,8,replace=False):
        e=np.zeros(N);e[j]=1e-5
        _,plus=forward(x,k+e);_,minus=forward(x,k-e)
        fd.append(float(s[0]@(plus-minus)/(2e-5)));ref.append(float(g[j]))
    err=float(np.max(np.abs(np.array(fd)-ref))/max(np.max(np.abs(ref)),1e-15))
    assert err<1e-6,err
    return err

def promote_greedy(low,d):
    # d[t] is the correction to the low-precision total error if t is promoted.
    flat=d.reshape(T,-1).copy()
    residual=low.reshape(-1).copy()
    norm=np.einsum("ij,ij->i",flat,flat)
    selected=np.zeros(T,dtype=bool)
    for _ in range(K):
        gain=2*(flat@residual)-norm
        gain[selected]=-np.inf
        i=int(np.argmax(gain));selected[i]=True;residual-=flat[i]
    return selected

def run(rng,family,case):
    x,k=problem(rng,family)
    cal=sensors(np.arange(P)*N/P,np.full(P,3.))
    hold=sensors((np.arange(P)*N/P+rng.uniform(.5,7.5,P))%N,rng.uniform(1,8,P))
    traj,_=forward(x,k)
    q8,s8=encode(traj,8);q16,s16=encode(traj,16)
    x8,x16=decode(q8,s8),decode(q16,s16)
    a,h=adjoints(cal,k),adjoints(hold,k)
    g=gradient(traj,h);den=np.linalg.norm(g)
    assert den>1e-14
    de8=x8-traj;de16=x16-traj;corr=x8-x16
    d=a*(np.roll(corr,-1,axis=-1)-corr)[:,None,:]
    low=gradient(de8,a)
    def choose(v):
        selected=np.zeros(T,dtype=bool);selected[np.argsort(-v,kind="stable")[:K]]=True
        return selected
    masks={"uniform":np.arange(T)%4==0,
        "random":choose(rng.random(T)),
        "state_norm":choose(np.sum(de8**2-de16**2,axis=1)),
        "sensitivity_norm":choose(np.linalg.norm(d.reshape(T,-1),axis=1)),
        "signed_greedy":promote_greedy(low,d)}
    row={"family":family,"case":case,"all_int8":float(np.linalg.norm(gradient(x8,h)-g)/den),
         "all_int16":float(np.linalg.norm(gradient(x16,h)-g)/den)}
    for method,mask in masks.items():
        assert int(mask.sum())==K
        # Reconstruct from independently selected encoded representations.
        scales=np.where(mask,s16,s8)
        flags=np.packbits(mask)
        assert flags.nbytes==20 and np.array_equal(np.unpackbits(flags).astype(bool),mask)
        xq=np.empty_like(traj)
        xq[mask]=decode(q16[mask],scales[mask])
        xq[~mask]=decode(q8[~mask],scales[~mask])
        payload=q16[mask].nbytes+q8[~mask].nbytes+scales.nbytes+flags.nbytes
        assert payload==26900
        actual=gradient(xq,h)-g
        predicted=gradient(de8,h)-gradient(np.where(mask[:,None],corr,0),h)
        assert np.linalg.norm(actual-predicted)<=1e-11*den
        row[method]=float(np.linalg.norm(actual)/den)
    return row

def main():
    fd=check_fd()
    rng=np.random.default_rng(SEED);rows=[]
    for family in FAMILIES:
        for j in range(24):rows.append(run(rng,family,j))
        print("verified",family,24,flush=True)
    stats={}
    for family in FAMILIES:
        rr=[r for r in rows if r["family"]==family]
        st={}
        for m in (*METHODS,"all_int8","all_int16"):
            v=np.array([r[m] for r in rr])
            st[m]={"median":float(np.median(v)),"p90":float(np.quantile(v,.9))}
        med_base=min(METHODS[:-1],key=lambda m:st[m]["median"])
        p90_base=min(METHODS[:-1],key=lambda m:st[m]["p90"])
        st["median_baseline"]=med_base;st["p90_baseline"]=p90_base
        st["median_reduction"]=1-st["signed_greedy"]["median"]/st[med_base]["median"]
        st["p90_ratio"]=st["signed_greedy"]["p90"]/st[p90_base]["p90"]
        stats[family]=st
    gate=sum(s["median_reduction"]>=.2 for s in stats.values())>=2 and all(s["p90_ratio"]<=1.1 for s in stats.values())
    out={"seed":SEED,"numpy":np.__version__,"cases":len(rows),"fd_normalized_max_error":fd,
         "fp64_state_payload_bytes":T*N*8,"mixed_payload_bytes":26900,
         "matched_methods":list(METHODS),"stats":stats,"gate_pass":gate,"rows":rows}
    (ROOT/"results.json").write_text(json.dumps(out,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print(json.dumps({k:v for k,v in out.items() if k!="rows"},indent=2),flush=True)
if __name__=="__main__":main()
