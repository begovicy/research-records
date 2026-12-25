"""R010: bounded, checkpointed arithmetic-consistency selection pilot."""
import ast, argparse, hashlib, json, os, pathlib, re, time, urllib.request
from fractions import Fraction

ROOT = pathlib.Path(__file__).resolve().parent
P = json.loads((ROOT / "protocol.json").read_text(encoding="utf-8"))
NUM = re.compile(r"[+-]?(?:\d{1,18}(?:\.\d{1,18})?|\.\d{1,18})(?:/[+-]?\d{1,18})?\Z")

def number(s):
    if not isinstance(s, str):
        raise ValueError("numeric values must be strings")
    s = s.strip()
    if not NUM.fullmatch(s):
        raise ValueError("invalid number")
    if "/" in s:
        a, b = s.split("/")
        return Fraction(a) / Fraction(b)
    return Fraction(s)

def calculate(s):
    if not isinstance(s, str) or len(s) > 120 or not re.fullmatch(r"[0-9.+*/()\-\s]+", s):
        raise ValueError("unsupported arithmetic")
    s = s.strip()
    tree = ast.parse(s, mode="eval")
    if sum(1 for _ in ast.walk(tree)) > 64:
        raise ValueError("expression too large")
    def walk(n):
        if isinstance(n, ast.Constant) and type(n.value) in (int, float):
            v = number(ast.get_source_segment(s, n))
        elif isinstance(n, ast.UnaryOp) and type(n.op) in (ast.UAdd, ast.USub):
            v = walk(n.operand) * (-1 if isinstance(n.op, ast.USub) else 1)
        elif isinstance(n, ast.BinOp) and type(n.op) in (ast.Add, ast.Sub, ast.Mult, ast.Div):
            a, b = walk(n.left), walk(n.right)
            if isinstance(n.op, ast.Add): v = a+b
            elif isinstance(n.op, ast.Sub): v = a-b
            elif isinstance(n.op, ast.Mult): v = a*b
            else: v = a/b
        else:
            raise ValueError("unsupported syntax")
        if max(v.numerator.bit_length(), v.denominator.bit_length()) > 160:
            raise ValueError("arithmetic limit")
        return v
    return walk(tree.body)

def analyze(content):
    result = {"answer": None, "consistent": False, "reason": "invalid_json"}
    try:
        d = json.loads(content)
        if not isinstance(d, dict): return result
        result["answer"] = str(number(d.get("answer")))
        result["reason"] = "invalid_steps"
        steps = d.get("steps")
        if not isinstance(steps, list) or not 1 <= len(steps) <= 16: return result
        values = []
        for step in steps:
            if not isinstance(step, dict): return result
            v = calculate(step.get("expression"))
            if v != number(step.get("result")):
                result["reason"] = "arithmetic_mismatch"
                return result
            values.append(v)
        if values[-1] != number(d["answer"]):
            result["reason"] = "final_mismatch"
            return result
        result.update(consistent=True, reason="consistent")
    except (ValueError, TypeError, KeyError, SyntaxError, ZeroDivisionError, OverflowError, RecursionError):
        pass
    return result

def self_test():
    assert calculate("0.1 + 0.2") == Fraction(3, 10)
    assert calculate("(2+3)*4/7") == Fraction(20, 7)
    assert calculate("-2*-3") == 6
    assert analyze('{"steps":[{"expression":"2+2","result":"4"}],"answer":"4"}')["consistent"]
    assert not analyze('{"steps":[{"expression":"2+2","result":"5"}],"answer":"5"}')["consistent"]
    assert not analyze('{"steps":[{"expression":"2+2","result":"4"}],"answer":"5"}')["consistent"]
    for expression in ("2**8", "5//2", "1/0", "__import__('os')", "2e3", "1<<2"):
        try: calculate(expression)
        except (ValueError, ZeroDivisionError, SyntaxError): pass
        else: raise AssertionError(expression)

def req(path, payload=None, timeout=5):
    base = "http://127.0.0.1:11434"
    headers = {"Content-Type": "application/json"}
    data = None if payload is None else json.dumps(payload).encode()
    with urllib.request.urlopen(urllib.request.Request(base+path, data=data, headers=headers), timeout=timeout) as response:
        return json.load(response)

def load_cases():
    raw = (ROOT / "test.jsonl").read_bytes()
    assert hashlib.sha256(raw).hexdigest() == P["source_sha256"]
    rows = [json.loads(line) for line in raw.splitlines()]
    assert len(rows) == 1319
    return rows

def gold(row):
    return str(number(row["answer"].rsplit("####",1)[1].strip().replace(",","")))

def atomic_json(path, obj, replace=False):
    if not replace and path.exists(): raise FileExistsError(path)
    temp = path.with_name(path.name+".tmp")
    with temp.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(obj,f,indent=2,ensure_ascii=False,allow_nan=False)
        f.write("\n"); f.flush(); os.fsync(f.fileno())
    if not replace and path.exists(): raise FileExistsError(path)
    os.replace(temp,path)

def saved(out, case, draw):
    p = out / f"{case:04d}-{draw}.json"
    if not p.exists(): return None
    d=json.loads(p.read_text(encoding="utf-8"))
    assert d["case_id"]==case and d["draw"]==draw
    assert d["model_digest"]==P["model_digest"]
    assert d["protocol_sha256"]==hashlib.sha256((ROOT/"protocol.json").read_bytes()).hexdigest()
    assert d["analysis"]==analyze(d["content"])
    return d

def score(rows,out):
    methods={m:{"correct":0,"wrong":0,"abstain":0} for m in ("first_draw","first_parseable","agreement","arithmetic")}
    completed=[]; partial=[]
    all_valid=[]
    for case in P["case_ids"]:
        ds=[saved(out,case,i) for i in range(P["draws"])]
        if not all(ds):
            if any(ds): partial.append(case)
            continue
        a,b=[d["analysis"] for d in ds]
        g=gold(rows[case])
        selected={
            "first_draw":a["answer"],
            "first_parseable":a["answer"] if a["answer"] is not None else b["answer"],
            "agreement":a["answer"] if a["answer"] is not None and a["answer"]==b["answer"] else None,
            "arithmetic":next((x["answer"] for x in (a,b) if x["consistent"]),None)}
        for m,v in selected.items():
            methods[m]["abstain" if v is None else "correct" if v==g else "wrong"]+=1
        all_valid.extend([a["consistent"],b["consistent"]])
        completed.append(case)
    complete=len(completed)==len(P["case_ids"])
    ar=methods["arithmetic"]
    gate=complete and ar["correct"]>=max(methods["first_draw"]["correct"],methods["first_parseable"]["correct"])+2 and ar["correct"]+ar["wrong"]>=6 and ar["wrong"]<=methods["agreement"]["wrong"]
    return {"study":"R010","model":P["model"],"model_digest":P["model_digest"],"planned_cases":len(P["case_ids"]),"completed_cases":completed,"partial_cases":partial,"completed_draws":sum(saved(out,c,d) is not None for c in P["case_ids"] for d in range(P["draws"])),"consistent_draws_in_completed_cases":sum(all_valid),"methods":methods,"gate_pass":gate if complete else None,"decision":"ADVANCE_TO_LARGER_EVALUATION" if gate else "HOLD" if complete else "INCOMPLETE","scope":"Arithmetic consistency only; not proof of semantic reasoning. Small sample, known prior art."}

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--max-new",type=int,default=2)
    args=ap.parse_args()
    if not 1<=args.max_new<=4: ap.error("max-new must be 1..4")
    self_test()
    rows=load_cases()
    lock=ROOT/".run.lock"
    try: fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY)
    except FileExistsError: raise SystemExit("R010 already locked; no writes")
    try:
        os.write(fd,str(os.getpid()).encode()); os.close(fd)
        tags=req("/api/tags")["models"]
        tag=next(x for x in tags if x["name"]==P["model"])
        assert tag["digest"]==P["model_digest"]
        assert req("/api/version")["version"]==P["ollama_version"]
        out=ROOT/"draws"; out.mkdir(exist_ok=True)
        count=0
        for case in P["case_ids"]:
            for draw in range(P["draws"]):
                if saved(out,case,draw) is not None: continue
                if count>=args.max_new: break
                q=rows[case]["question"]
                seed=P["seed"]+case*P["draws"]+draw
                prompt=("Solve the math word problem. Return only a JSON object with keys steps and answer. "
                    "steps is a list of objects with expression and result, both strings. Use only numeric "
                    "arithmetic with + - * / and parentheses, no variables or code. Each result must be exact. "
                    "Use decimal strings or fractions; last result must equal answer. "
                    "Do not copy irrelevant calculations. Question: "+q)
                t=time.monotonic()
                response=req("/api/chat",{"model":P["model"],"messages":[{"role":"user","content":prompt}],"format":"json","stream":False,"options":{"seed":seed,"temperature":P["temperature"],"num_ctx":P["num_ctx"],"num_predict":P["num_predict"]},"keep_alive":"2m"},25)
                content=response["message"]["content"]
                result={"case_id":case,"draw":draw,"seed":seed,"model_digest":P["model_digest"],"protocol_sha256":hashlib.sha256((ROOT/"protocol.json").read_bytes()).hexdigest(),"content":content,"analysis":analyze(content),"elapsed_s":round(time.monotonic()-t,3),"eval_count":response.get("eval_count"),"done_reason":response.get("done_reason")}
                atomic_json(out/f"{case:04d}-{draw}.json",result)
                count+=1
                print(json.dumps({"case":case,"draw":draw,"reason":result["analysis"]["reason"],"seconds":result["elapsed_s"]}),flush=True)
            if count>=args.max_new: break
        report=score(rows,out)
        atomic_json(ROOT/"progress.json",report,replace=True)
        print(json.dumps(report,indent=2),flush=True)
    finally:
        lock.unlink()

if __name__=="__main__": main()
