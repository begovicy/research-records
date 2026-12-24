"""Predeclared R001 synthetic experiment. Integer arithmetic, fixed seeds."""
from pathlib import Path
import json
import numpy as np

N=10
M=6
COUNT=200
SEED=20261225
REGIMES=("independent","shared","shared_near_tie")
METHODS=("refresh_all","separate_greedy","pairwise_greedy","pairwise_lookahead")
MASK=((np.arange(1<<N)[:,None]>>np.arange(N))&1).astype(np.int64)

def generate(regime,rng):
    a=rng.integers(-5,6,size=(M,N))
    if regime!="independent":
        a[:,:4]=rng.integers(-8,9,size=4)
    b=rng.integers(-20,21,size=M)
    l=rng.integers(-10,5,size=N)
    u=l+rng.integers(2,15,size=N)
    x=rng.integers(l,u+1)
    cost=rng.integers(1,11,size=N)
    if regime=="shared_near_tie":
        # Set intercepts using the known prior midpoint, not the hidden realization.
        b=-(a@(l+u)//2)+rng.integers(-4,5,size=M)
    return a,b,l,u,x,cost

def margins(a,b,l,u,separate=False):
    """Doubled exact lower bounds on score_i-score_j (no floats)."""
    diff=a[:,None,:]-a[None,:,:]
    penalty=(abs(a[:,None,:])+abs(a[None,:,:])) if separate else abs(diff)
    center=2*(b[:,None]-b[None,:])+diff@(l+u)
    lower=center-penalty@(u-l)
    # Lowest action id wins ties. Doubled integer margin must be >=2 for i>j.
    lower-=2*(np.arange(M)[:,None]>np.arange(M)[None,:])
    np.fill_diagonal(lower,0)
    return lower,penalty

def candidate(a,b,l,u):
    return int(np.argmax(2*b+a@(l+u)))

def choose_greedy(a,b,l,u,cost,separate):
    i=candidate(a,b,l,u)
    low,p=margins(a,b,l,u,separate)
    active=low[i]<0
    scores=(p[i,active,:]*(u-l)).sum(axis=0)/cost
    scores[l==u]=-1
    return int(np.argmax(scores))

def deficit(a,b,l,u):
    low,_=margins(a,b,l,u)
    # Best possible candidate, sum of unresolved worst-case pairwise deficits.
    return int(np.maximum(-low,0).sum(axis=1).min())

def choose_lookahead(a,b,l,u,cost):
    base=deficit(a,b,l,u)
    scores=np.full(N,-np.inf)
    for j in np.flatnonzero(l!=u):
        # Three-point discrete heuristic, not an assumption needed for correctness.
        d=[]
        for v in (l[j],(l[j]+u[j])//2,u[j]):
            ll=l.copy();uu=u.copy();ll[j]=uu[j]=v
            d.append(deficit(a,b,ll,uu))
        scores[j]=(base-sum(d)/3)/cost[j]
    return int(np.argmax(scores))

def run(a,b,l,u,x,cost,method):
    l=l.copy();u=u.copy();spent=0;queries=0
    if method=="refresh_all":
        spent=int(cost.sum());queries=N;l=x.copy();u=x.copy()
    else:
        for _ in range(N+1):
            low,_=margins(a,b,l,u,method=="separate_greedy")
            valid=np.flatnonzero((low>=0).all(axis=1))
            if len(valid):break
            j=choose_lookahead(a,b,l,u,cost) if method=="pairwise_lookahead" else choose_greedy(a,b,l,u,cost,method=="separate_greedy")
            assert l[j]!=u[j],"Attempt to refresh a resolved observation"
            l[j]=u[j]=x[j];spent+=int(cost[j]);queries+=1
        else:raise AssertionError("No winner after full refresh")
    low,_=margins(a,b,l,u,method=="separate_greedy")
    valid=np.flatnonzero((low>=0).all(axis=1))
    assert len(valid)==1
    w=int(valid[0])
    # Independent brute-force corner verifier, argmax includes tie convention.
    corners=l+MASK*(u-l)
    actual=np.argmax(corners@a.T+b,axis=1)
    assert np.all(actual==w)
    assert w==int(np.argmax(a@x+b))
    return spent,queries

def oracle(a,b,l,u,x,cost):
    # Offline minimum over all 2^N refresh subsets for the true winner.
    # It sees the hidden snapshot, unlike the online strategies.
    w=int(np.argmax(a@x+b))
    diff=a[w]-a
    L=l+MASK*(x-l);U=u+MASK*(x-u)
    lower=2*(b[w]-b)+(L+U)@diff.T-(U-L)@abs(diff).T
    lower-=2*(w>np.arange(M))
    feasible=(lower>=0).all(axis=1)
    assert feasible[-1]
    return int((MASK@cost)[feasible].min())

def main():
    rng=np.random.default_rng(SEED)
    rows=[]
    for regime in REGIMES:
        for i in range(COUNT):
            a,b,l,u,x,cost=generate(regime,rng)
            opt=oracle(a,b,l,u,x,cost)
            row={"regime":regime,"case":i,"oracle_cost":opt}
            for method in METHODS:
                spent,q=run(a,b,l,u,x,cost,method)
                assert spent>=opt
                row[method]={"cost":spent,"queries":q}
            rows.append(row)
        print("verified",regime,COUNT,flush=True)
    stats={}
    for regime in REGIMES:
        rr=[r for r in rows if r["regime"]==regime]
        stats[regime]={}
        for method in METHODS:
            costs=np.array([r[method]["cost"] for r in rr])
            opts=np.array([r["oracle_cost"] for r in rr])
            stats[regime][method]={"mean_cost":float(costs.mean()),"median_cost":float(np.median(costs)),
                "mean_regret":float((costs-opts).mean()),"zero_query_cases":int((costs==0).sum()),
                "mean_queries":float(np.mean([r[method]["queries"] for r in rr])),
                "optimal_cases":int((costs==opts).sum())}
        stats[regime]["oracle_mean_cost"]=float(np.mean([r["oracle_cost"] for r in rr]))
    reductions={k:1-v["pairwise_lookahead"]["mean_cost"]/v["pairwise_greedy"]["mean_cost"] for k,v in stats.items()}
    gate=sum(v>=.15 for v in reductions.values())>=2
    out={"seed":SEED,"numpy":np.__version__,"cases":len(rows),"methods":list(METHODS),"certificate_failures":0,
         "certificate_checks":len(rows)*len(METHODS),"lookahead_cost_reduction_vs_pairwise_greedy":reductions,
         "gate_pass":gate,"stats":stats,"rows":rows}
    Path(__file__).with_name("results.json").write_text(json.dumps(out,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({k:v for k,v in out.items() if k!="rows"},indent=2),flush=True)
if __name__=="__main__":main()
