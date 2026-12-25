"""Offline independent arithmetic and outcome audit; no model calls or eval."""
import hashlib,json,pathlib,re
from fractions import Fraction
R=pathlib.Path(__file__).resolve().parent
p=json.loads((R/"protocol.json").read_text(encoding="utf-8"))
progress=json.loads((R/"progress.json").read_text(encoding="utf-8"))
raw=(R/"test.jsonl").read_bytes()
assert hashlib.sha256(raw).hexdigest()==p["source_sha256"]
data=[json.loads(x) for x in raw.splitlines()]
assert len(data)==1319
PH=hashlib.sha256((R/"protocol.json").read_bytes()).hexdigest()
N=r"[+-]?(?:\d{1,18}(?:\.\d{1,18})?|\.\d{1,18})(?:/[+-]?\d{1,18})?"
def num(x):
    if not isinstance(x,str) or not re.fullmatch(N,x.strip()):
        raise ValueError("numeric format")
    a=x.strip().split("/")
    return Fraction(a[0]) if len(a)==1 else Fraction(a[0])/Fraction(a[1])
def expr(s):
    if not isinstance(s,str) or len(s)>120:
        raise ValueError("expression length")
    s=s.strip()
    tokens=re.findall(r"\d+(?:\.\d*)?|\.\d+|[()+*/-]|\S",s)
    if len(tokens)>64:
        raise ValueError("token limit")
    i=0
    def bounded(v):
        if max(v.numerator.bit_length(),v.denominator.bit_length())>160:
            raise ValueError("arithmetic limit")
        return v
    def factor():
        nonlocal i
        if i>=len(tokens): raise ValueError("missing operand")
        t=tokens[i];i+=1
        if t in ("+","-"):
            return bounded(factor()*(1 if t=="+" else -1))
        if t=="(":
            a=addition()
            if i>=len(tokens) or tokens[i]!=")":raise ValueError("unclosed")
            i+=1;return a
        return bounded(num(t))
    def multiply():
        nonlocal i
        a=factor()
        while i<len(tokens) and tokens[i] in ("*","/"):
            op=tokens[i];i+=1;b=factor()
            a=bounded(a*b if op=="*" else a/b)
        return a
    def addition():
        nonlocal i
        a=multiply()
        while i<len(tokens) and tokens[i] in ("+","-"):
            op=tokens[i];i+=1;b=multiply()
            a=bounded(a+b if op=="+" else a-b)
        return a
    v=addition()
    if i!=len(tokens): raise ValueError("trailing tokens")
    return v
def check(content):
    a=None;ok=False
    try:
        d=json.loads(content)
        if not isinstance(d,dict):return a,ok
        a=num(d.get("answer"))
        steps=d.get("steps")
        if not isinstance(steps,list) or not 1<=len(steps)<=16:return a,ok
        last=None
        for s in steps:
            if not isinstance(s,dict):return a,ok
            last=expr(s.get("expression"))
            if last!=num(s.get("result")):return a,ok
        ok=last==a
    except (ValueError,TypeError,ZeroDivisionError,RecursionError,OverflowError):
        pass
    return a,ok
assert expr("0.1+0.2")==Fraction(3,10)
assert expr("(2+3)*4/7")==Fraction(20,7)
for bad in ["2**8","5//2","1/0","1<<2","__import__('os')"]:
    try:expr(bad)
    except (ValueError,ZeroDivisionError):pass
    else:raise AssertionError(bad)
methods={k:dict(correct=0,wrong=0,abstain=0) for k in ("first_draw","first_parseable","agreement","arithmetic")}
rows=[];good=bad=0;verified=0;invalid_answer=0;files={}
for case in p["case_ids"]:
    gs=num(data[case]["answer"].rsplit("####",1)[1].strip().replace(",",""))
    ds=[]
    for draw in range(p["draws"]):
        f=R/"draws"/f"{case:04d}-{draw}.json"
        files[f.name]=hashlib.sha256(f.read_bytes()).hexdigest()
        d=json.loads(f.read_text(encoding="utf-8"))
        assert d["case_id"]==case and d["draw"]==draw and d["seed"]==p["seed"]+case*p["draws"]+draw
        assert d["protocol_sha256"]==PH and d["model_digest"]==p["model_digest"]
        a,ok=check(d["content"])
        assert (str(a) if a is not None else None)==d["analysis"]["answer"]
        assert ok==d["analysis"]["consistent"]
        verified+=1
        if a is None:invalid_answer+=1
        if ok:
            if a==gs:good+=1
            else:bad+=1
        ds.append((a,ok))
    a,b=ds
    vals={"first_draw":a[0],"first_parseable":a[0] if a[0] is not None else b[0],"agreement":a[0] if a[0] is not None and a[0]==b[0] else None,"arithmetic":next((v for v,ok in ds if ok),None)}
    outcome={k:"abstain" if v is None else "correct" if v==gs else "wrong" for k,v in vals.items()}
    for k,v in outcome.items():methods[k][v]+=1
    rows.append({"case_id":case,"arithmetic_consistent_draws":sum(ok for _,ok in ds),"outcomes":outcome})
assert verified==16 and progress["completed_cases"]==p["case_ids"]
assert methods==progress["methods"] and good+bad==progress["consistent_draws_in_completed_cases"]
assert progress["gate_pass"] is False and progress["decision"]=="HOLD"
out={"study":"R010","verification":"independent recursive-descent rational arithmetic parser; no model inference","verified_draws":verified,"source_sha256":p["source_sha256"],"protocol_sha256":PH,"raw_output_sha256":files,"methods":methods,"case_outcomes":rows,"consistent_draws_correct":good,"consistent_draws_wrong":bad,"unparseable_numeric_answers":invalid_answer,"matches_primary":True,"decision":"HOLD","limitations":"8 randomly preselected test cases; no generalization or novelty claim; arithmetic validity does not prove semantic correctness; same dataset and saved outputs, not independent generation."}
with (R/"audit.json").open("x",encoding="utf-8") as f:json.dump(out,f,indent=2);f.write("\n")
print(json.dumps({k:v for k,v in out.items() if k not in ("raw_output_sha256","case_outcomes")},indent=2))
