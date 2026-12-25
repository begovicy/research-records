"""Restricted, box-bounded offline planning and causal storage-reserve replay.

This is not hardware control or an uncertainty forecasting system.
"""
import argparse
import csv
import json
import math

ETA = 0.95

def _parameters(capacity, charge_power, discharge_power, initial, terminal):
    C,Pc,Pd,s0,sf=map(float,(capacity,charge_power,discharge_power,initial,terminal))
    if not all(map(math.isfinite,(C,Pc,Pd,s0,sf))):
        raise ValueError("parameters must be finite")
    if min(C,Pc,Pd,s0,sf)<0 or s0>C or sf>C:
        raise ValueError("require nonnegative powers and SOC within capacity")
    return C,Pc,Pd,s0,sf

def _series(values):
    v=[float(x) for x in values]
    if not v or not all(math.isfinite(x) and x>=0 for x in v):
        raise ValueError("load must be a nonempty finite nonnegative series")
    return v

def _reserve(upper,cap,C,Pc,Pd,s0,sf):
    r=[0.]*(len(upper)+1);r[-1]=sf
    for i in range(len(upper)-1,-1,-1):
        d=upper[i]-cap
        if d>Pd+1e-10:return None
        a=ETA*min(Pc,max(-d,0.))-max(d,0.)/ETA
        r[i]=max(0.,r[i+1]-a)
        if not math.isfinite(r[i]) or r[i]>C+1e-10:return None
    return r if r[0]<=s0+1e-10 else None

def plan(upper,capacity,charge_power,discharge_power,initial,terminal):
    u=_series(upper)
    C,Pc,Pd,s0,sf=_parameters(capacity,charge_power,discharge_power,initial,terminal)
    lo=0.;hi=max(u)+Pc
    if not math.isfinite(hi):raise ValueError("load/power too large")
    if _reserve(u,hi,C,Pc,Pd,s0,sf) is None:
        raise ValueError("terminal SOC unreachable even with unrestricted grid")
    tol=1e-8*max(1.,hi)
    for _ in range(80):
        if hi-lo<=tol:break
        mid=lo+(hi-lo)/2
        if _reserve(u,mid,C,Pc,Pd,s0,sf) is None:lo=mid
        else:hi=mid
    cap=min(max(u)+Pc,hi+2*tol)
    r=_reserve(u,cap,C,Pc,Pd,s0,sf)
    if r is None:raise ArithmeticError("numerical reserve infeasibility")
    return {"upper_kw":u,"cap_kw":cap,"reserve_kwh":r,"capacity_kwh":C,
            "charge_power_kw":Pc,"discharge_power_kw":Pd,
            "initial_kwh":s0,"terminal_kwh":sf}

def replay(planning,actual,greedy=False):
    v=_series(actual);u=planning["upper_kw"];r=planning["reserve_kwh"]
    C,Pc,Pd,s0,sf=_parameters(planning["capacity_kwh"],planning["charge_power_kw"],
                             planning["discharge_power_kw"],planning["initial_kwh"],
                             planning["terminal_kwh"])
    g=float(planning["cap_kw"]);s=s0
    if len(v)!=len(u) or len(r)!=len(u)+1 or any(x>y+1e-10 for x,y in zip(v,u)):
        raise ValueError("actual load must stay within the planned upper envelope")
    if not math.isfinite(g) or g<0:raise ValueError("invalid cap")
    ch=[];dis=[];soc=[];grid=[]
    # Each action uses only current load, current SOC and precomputed reserve.
    for t,x in enumerate(v):
        if x>g:
            c=0.;d=x-g
        else:
            d=0.
            available=min(Pc,g-x,max(0.,(C-s)/ETA))
            c=available if greedy else min(available,max(0.,(r[t+1]-s)/ETA))
        s=s+ETA*c-d/ETA
        if d>Pd+1e-8 or s<-1e-8 or s>C+1e-8 or s<r[t+1]-1e-8:
            raise ArithmeticError("reserve or power constraint violation")
        ch.append(c);dis.append(d);soc.append(s);grid.append(x+c-d)
    if s<sf-1e-8:raise ArithmeticError("terminal constraint violation")
    return {"charge_kw":ch,"discharge_kw":dis,"soc_kwh":soc,"grid_kw":grid,
            "charge_kwh":math.fsum(ch),"discharge_kwh":math.fsum(dis)}

def main():
    p=argparse.ArgumentParser(description="Simulated robust battery peak-cap planner; no physical device control")
    p.add_argument("csv",help="CSV columns upper_kw, actual_kw (nonnegative hourly kW)")
    for name in ("capacity-kwh","charge-power-kw","discharge-power-kw","initial-kwh","terminal-kwh"):
        p.add_argument("--"+name,type=float,required=True)
    p.add_argument("--output",required=True,help="new JSON output path (will not overwrite)")
    args=p.parse_args()
    try:
        with open(args.csv,encoding="utf-8-sig",newline="") as f:
            rows=list(csv.DictReader(f))
        u=[float(r["upper_kw"]) for r in rows];v=[float(r["actual_kw"]) for r in rows]
        pl=plan(u,args.capacity_kwh,args.charge_power_kw,args.discharge_power_kw,args.initial_kwh,args.terminal_kwh)
        z=replay(pl,v)
        with open(args.output,"x",encoding="utf-8") as f:
            json.dump({"plan":pl,"replay":z},f,indent=2,allow_nan=False);f.write("\n")
        print(json.dumps({"cap_kw":pl["cap_kw"],"charge_kwh":z["charge_kwh"]}))
    except (ValueError,ArithmeticError,OSError,KeyError) as e:
        p.error(str(e))
if __name__=="__main__":main()
