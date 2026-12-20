"""Two-pass experiment. Lock predictions to disk before opening gold targets."""
import argparse
import hashlib
import json
import platform
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

from scripts.check_data_leakage import LOCK, hashes
from scripts.datasets import ROOT, DATA, read, write, SCHEMAS
from scripts.validate import require

OUT = ROOT / "experiments/phase2"
FILES = [ROOT/"scopelean.py", ROOT/"scripts/phase2_worker.py", Path(__file__).resolve(),
         *sorted((ROOT/"stage1").glob("*.py"))]
SCHEMAS["measurements"] = ("record_id group engine text status math task category reason question "
                           "match quantifiers domains median_ns")
DOMAINS = {"ℕ":"Nat","ℤ":"Int","ℝ":"Real","ℚ":"Rat"}


def digest(path):
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def revision():
    return {p.relative_to(ROOT).as_posix():digest(p) for p in FILES}


def store(path, data):
    with path.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def predict(items):
    with tempfile.TemporaryDirectory() as folder:
        temp = Path(folder)
        (temp/"stage1").mkdir()
        for path in FILES:
            if path.name != "phase2_benchmark.py":
                target = temp/"stage1" if path.parent.name == "stage1" else temp
                shutil.copyfile(path, target/path.name)
        code = "import sys,runpy;sys.path.insert(0,'.');runpy.run_module('phase2_worker',run_name='__main__')"
        result = subprocess.run([sys.executable,"-I","-B","-X","utf8","-c",code], cwd=temp,
                                input=json.dumps(items), encoding="utf-8", capture_output=True, timeout=120)
        if result.returncode:
            raise RuntimeError(result.stderr)
        return json.loads(result.stdout)


def parse_formula(text):
    """Independent reader for the pilot target subset and legacy rendered formulas."""
    s = text.split("↔")[-1].strip()
    s = re.sub(r"∃ n > (\d+),", r"∃ n : ℕ, n > \1 ∧", s)
    s = re.sub(r"\)\s+\(", ", ∀ ", s)
    s = re.sub(r"a\s*\(?([a-zA-Z])\)?", r"a[\1]", s)
    ts = re.findall(r"a\[[a-zA-Z]\]|\d+|[^\s()]", s)
    pos = 0

    def take():
        nonlocal pos
        v = ts[pos]
        pos += 1
        return v

    def term():
        v = take()
        if v.startswith("a["):
            return ["apply","a",v[2]]
        return int(v) if v.isdigit() else v

    def expr(level=0):
        if ts[pos] in ("∀", "∃"):
            op = "all" if take()=="∀" else "some"
            var = take()
            require(take()==":", "Binder type missing")
            d = DOMAINS[take()]
            require(take()==",", "Binder comma missing")
            return [op, var, d, expr()]
        lhs = term()
        op = take()
        require(op in ("=", "≠", "<", ">", "≤", "≥"), "Unexpected pilot expression")
        t = [op,lhs,term()]
        precedence = {"→":1, "∨":2, "∧":3}
        while pos < len(ts) and precedence.get(ts[pos],-1) >= level:
            op = take()
            t = [{"→":"if","∨":"or","∧":"and"}[op], t, expr(precedence[op])]
        return t

    result = expr()
    require(pos == len(ts), "Unconsumed reference tokens")
    return result


def canonical(t, env=None):
    """Alpha rename, lower positive domains and orient reversed order comparisons."""
    env = {} if env is None else env
    if not isinstance(t,list):
        return env.get(t,t)
    op = t[0]
    if op in ("all","some","unique","solutions"):
        _, x, d, inner = t
        if d=="Pos":
            d = "Nat"
            inner = ["if" if op=="all" else "and",[">",x,0],inner]
        return [op,d,canonical(inner,{**env,x:f"v{len(env)}"})]
    if op in (">","≥"):
        return ["<" if op==">" else "≤", canonical(t[2],env),canonical(t[1],env)]
    return [op, *(canonical(x,env) for x in t[1:])]


def signatures(tree):
    qs, ds = [], []
    def visit(t):
        if not isinstance(t,list):
            return
        if t[0] in ("all","some","unique","solutions"):
            qs.append(t[0])
            ds.append(t[1])
        for c in t[1:]:
            visit(c)
    visit(tree)
    return qs,ds


def targets(name):
    if name == "development":
        refs = read(DATA/"mathdb_evaluation.csv","mathdb_evaluation")
        return {r["target_id"]:parse_formula(r["reference_lean"]) for r in refs}
    if name == "challenge":
        return json.loads((OUT/"challenge_gold.json").read_text(encoding="utf-8"))
    return {r["record_id"].split("-")[0]:json.loads(r["structured_ast"])
            for r in read(DATA/"synthetic_mathematics.csv","synthetic_mathematics") if r["split"]=="testing"}


def score(rows, keys, refs):
    results = []
    for r in rows:
        key, group, lookup = keys[r["position"]]
        gold = refs.get(lookup)
        require(gold is not None or group=="stress", f"Missing gold for {key}")
        result = dict(record_id=key, group=group, match="unscored" if gold is None else "deferred",
                      quantifiers="",domains="")
        result.update({k:v for k,v in r.items() if k in SCHEMAS["measurements"].split()})
        if gold and r["math"]:
            actual = canonical(r["tree"] or parse_formula(r["math"]))
            reference = canonical(gold)
            q,d = signatures(actual)
            qref,dref = signatures(reference)
            result.update(match="match" if actual==reference else "inconclusive",
                          quantifiers=str(q==qref), domains=str(d==dref))
        results.append(result)
    return results


def summarize(rows):
    scored = [r for r in rows if r["match"]!="unscored"]
    times = [r["median_ns"] for r in rows]
    return dict(total=len(rows), references=len(scored), emitted=sum(bool(r["math"]) for r in rows),
                scored_outputs=sum(bool(r["math"]) for r in scored),
                matches=sum(r["match"]=="match" for r in rows),
                quantifiers=sum(r["quantifiers"]=="True" for r in rows),
                domains=sum(r["domains"]=="True" for r in rows),
                inconclusive=sum(r["match"]=="inconclusive" for r in rows),
                questions=sum(bool(r["question"]) for r in rows),
                referrals=sum(r["status"] in ("review","clarify") for r in rows),
                unsupported=sum(r["status"]=="unsupported" for r in rows),
                mean_us=round(statistics.mean(times)/1000,2),
                median_us=round(statistics.median(times)/1000,2),
                reasons=Counter(r["category"] for r in rows if r["category"]))


def inputs(name):
    if name == "development":
        pilot = read(DATA/"pilot.csv", "pilot")
        return ([(r["input"],dict(sequence_domain=r["type"],natural_start=0)) for r in pilot],
                [(r["record_id"],r["group"],r["key"]) for r in pilot])
    if name == "challenge":
        prompts = json.loads((OUT/"challenge_inputs.json").read_text(encoding="utf-8"))
        return ([(r["text"],r["context"]) for r in prompts],
                [(r["id"],r["family"],r["id"]) for r in prompts])
    prompts = [(r,group) for group in ("inputs","paraphrases")
               for r in read(DATA/f"testing/{group}.csv","inputs")]
    return ([(r["english_statement"],{}) for r,_ in prompts],
            [(r["record_id"],g,r["record_id"].split("-")[0]) for r,g in prompts])


def run(name, folder):
    require(hashes()==json.loads(LOCK.read_text()), "Dataset drift")
    if name != "development":
        freeze = json.loads((OUT/"freeze.json").read_text())
        require(revision()==freeze["files"], "Engine or scoring protocol changed")
        if name == "challenge":
            require(all(digest(OUT/f)==h for f,h in json.loads((OUT/"challenge_lock.json").read_text()).items()),
                    "Challenge changed")
    items, keys = inputs(name)
    folder.mkdir(parents=True,exist_ok=False)
    pred = folder/"predictions.json"
    store(pred,predict(items))
    checksum = digest(pred)
    store(folder/"run.json",dict(python=sys.version,platform=platform.platform(),files=revision(),
                                 predictions_sha256=checksum))
    rows = score(json.loads(pred.read_text(encoding="utf-8")),keys,targets(name))
    write(folder/"results.csv","measurements",rows)
    report = {group:{engine:summarize([r for r in rows if r["engine"]==engine
                    and (group=="total" or r["group"]==group)]) for engine in ("legacy","current")}
              for group in ["total",*sorted({r["group"] for r in rows})]}
    store(folder/"metrics.json",report)
    print(json.dumps(report["total"],indent=2))


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("name",choices=["development","freeze","heldout","challenge"])
    p.add_argument("--output",type=Path)
    args=p.parse_args()
    if args.name=="freeze":
        previous=json.loads((OUT/"development/run.json").read_text())
        require(previous["files"]==revision(),"Run development with this revision first")
        store(OUT/"freeze.json", dict(files=revision(),development=previous["predictions_sha256"]))
    else:
        run(args.name,args.output or OUT/args.name)
