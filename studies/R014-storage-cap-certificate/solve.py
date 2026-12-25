"""R014 offline peak-cap prototype. Input demand: nonnegative hourly kW."""
import argparse,csv,json,math
import numpy as np

def solve(demand,capacity,power,initial=None,terminal=None,charge_eff=.95,discharge_eff=.95):
    l=np.asarray(demand,dtype=np.float64)
    if l.ndim!=1 or len(l)==0 or not np.all(np.isfinite(l)) or np.any(l<0):
        raise ValueError("demand must be a nonempty finite nonnegative 1-D series")
    C=float(capacity);P=float(power)
    s0=C/2 if initial is None else float(initial)
    sf=s0 if terminal is None else float(terminal)
    ec=float(charge_eff);ed=float(discharge_eff)
    if not all(math.isfinite(v) for v in (C,P,s0,sf,ec,ed)):
        raise ValueError("parameters must be finite")
    if C<0 or P<0 or not 0<=sf<=s0<=C or not 0<ec<=1 or not 0<ed<=1:
        raise ValueError("require C,P >= 0, 0 <= terminal <= initial <= C, 0 < efficiencies <= 1")
    def trajectory(g):
        excess=np.maximum(l-g,0)
        if np.max(excess)>P+1e-10:return None
        a=ec*np.minimum(P,np.maximum(g-l,0))-excess/ed
        cs=np.cumsum(a)
        s=cs+np.minimum(s0,C-np.maximum.accumulate(np.maximum(cs,0)))
        return s
    lo=0.;hi=float(np.max(l));tol=1e-8*max(1.,hi)
    for _ in range(64):
        if hi-lo<=tol:break
        mid=(hi+lo)/2;s=trajectory(mid)
        if s is not None and s.min()>=-1e-10 and s[-1]>=sf-1e-10:hi=mid
        else:lo=mid
    g=min(float(np.max(l)),hi+2*tol)
    s=trajectory(g)
    delta=np.diff(np.r_[s0,s]);c=np.maximum(delta,0)/ec;d=np.maximum(-delta,0)*ed;grid=l+c-d
    residual=max(0.,float(np.max(c-P)),float(np.max(d-P)),float(-np.min(s)),float(np.max(s-C)),float(sf-s[-1]),float(np.max(grid-g)),float(-np.min(grid)))
    if residual>5e-7*max(1.,C,P,float(np.max(l))):raise ArithmeticError("numerical feasibility check failed")
    return {"peak_cap_kw":g,"grid_kw":grid,"charge_kw":c,"discharge_kw":d,"soc_kwh":s,"max_constraint_residual":residual}

def main():
    p=argparse.ArgumentParser(description="Offline constant-efficiency peak-cap bound (not a real-time battery controller)")
    p.add_argument("csv",help="hourly CSV with demand_kw column")
    p.add_argument("--capacity-kwh",type=float,required=True)
    p.add_argument("--power-kw",type=float,required=True)
    p.add_argument("--initial-kwh",type=float)
    p.add_argument("--terminal-kwh",type=float)
    p.add_argument("--output",required=True,help="new JSON output path; refuses overwrite")
    a=p.parse_args()
    try:
        with open(a.csv,encoding="utf-8-sig",newline="") as f:
            reader=csv.DictReader(f)
            if "demand_kw" not in (reader.fieldnames or []):raise ValueError("missing demand_kw column")
            demand=[float(row["demand_kw"]) for row in reader]
        result=solve(demand,a.capacity_kwh,a.power_kw,a.initial_kwh,a.terminal_kwh)
        with open(a.output,"x",encoding="utf-8") as f:
            json.dump({k:v.tolist() if isinstance(v,np.ndarray) else v for k,v in result.items()},f,indent=2,allow_nan=False)
            f.write("\n")
        print(json.dumps({k:v for k,v in result.items() if not isinstance(v,np.ndarray)}))
    except (ValueError,ArithmeticError,OSError,KeyError) as e:p.error(str(e))
if __name__=="__main__":main()
