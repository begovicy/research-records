"""Independent dense forward-sensitivity audit for three seeded cases."""
import json
from pathlib import Path
import numpy as np
from experiment import N,T,DT,problem,sensors,adjoints,gradient,forward,FAMILIES
ROOT=Path(__file__).parent
rng=np.random.default_rng(77125)
checks=[]
for fam in FAMILIES:
    x,k=problem(rng,fam)
    probes=sensors([.3,17.4,65.9,127.4],[1.5,3.2,6.1,2.])
    trajectory,_=forward(x,k)
    expected=gradient(trajectory,adjoints(probes,k))
    # Construct state-transition matrix and differentiate the forward recurrence,
    # without using the adjoint recurrence or its gradient assembly.
    A=np.eye(N);J=np.zeros((N,N));idx=np.arange(N);nxt=(idx+1)%N
    for j in idx:
        i=(j+1)%N
        A[j,j]-=DT*k[j];A[i,i]-=DT*k[j]
        A[j,i]+=DT*k[j];A[i,j]+=DT*k[j]
    assert np.max(abs(A.sum(axis=1)-1))<1e-14
    assert A.min()>=0
    for t in range(T):
        dx=x[nxt]-x
        J=A@J
        J[idx,idx]+=DT*dx
        J[nxt,idx]-=DT*dx
        x=A@x
    actual=probes@J
    rel=float(np.linalg.norm(actual-expected)/np.linalg.norm(expected))
    assert rel<1e-12
    checks.append({"family":fam,"relative_frobenius_error":rel})
r=json.loads((ROOT/"results.json").read_text(encoding="utf-8"))
assert len(r["rows"])==72 and r["gate_pass"] is False
out={"verified":True,"checks":checks,"description":"independent dense forward-sensitivity recurrence, three new cases; does not validate statistical generalization"}
(ROOT/"audit.json").write_text(json.dumps(out,indent=2)+"\n",encoding="utf-8")
print(json.dumps(out,indent=2))
