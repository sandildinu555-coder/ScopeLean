"""Phase 2.5 release and experiment commands. Never write to earlier releases."""
from collections import Counter
import argparse
import json
from pathlib import Path
import platform
import shutil
import statistics
import subprocess
import sys
import tempfile

from scripts.phase2_benchmark import (ROOT, DATA, OUT as PREVIOUS, revision, digest, store,
    read, write, SCHEMAS, inputs, targets, canonical, signatures, require, hashes, LOCK)
from scripts.p25_worker import fit

OUT = ROOT/"experiments/phase2_5"
FILES = [*sorted((ROOT/"stage25").glob("*.py")), ROOT/"scripts/p25_worker.py", Path(__file__).resolve()]
SCHEMAS["phase25"] = ("id group engine english expected_topic topic lexical status question reason "
                      "math expected_task task match quantifiers domains median_ns")
TOPICS = {"series-A":"sequence_start", "series-B":"sequence_start", "counting":"natural_start",
          "scalars":"default_domain","angles":"angle_unit","logs":"log_base","order":"increasing",
          "graphs":"parallel_edges","scope":"dependency","logic":"alternatives","restriction":"division",
          "grouping":"grouping","negation":"negation","grammar":"clear"}


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def verify_previous():
    require(revision()==load(PREVIOUS/"freeze.json")["files"],"Phase 2 changed")
    require(hashes()==load(LOCK),"Frozen dataset changed")
    for name,h in load(OUT/"preserved.json").items():
        require(digest(ROOT/name)==h, f"Earlier artifact changed: {name}")


def version():
    return {p.relative_to(ROOT).as_posix():digest(p) for p in FILES}


def training():
    prompts = read(DATA/"clarifications.csv","clarifications")
    examples = [(r["original_statement"],TOPICS[r["source_context_id"]]) for r in prompts]
    examples.extend((text,"clear") for text,_ in inputs("challenge")[0])
    return examples


def worker(items, model):
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        for package in ("stage1","stage25"):
            (folder/package).mkdir()
            for p in (ROOT/package).glob("*.py"):
                shutil.copyfile(p,folder/package/p.name)
        shutil.copyfile(ROOT/"scripts/p25_worker.py",folder/"p25_worker.py")
        store(folder/"classifier.json",model)
        cmd = "import sys,runpy;sys.path.insert(0,'.');runpy.run_module('p25_worker',run_name='__main__')"
        result = subprocess.run([sys.executable,"-I","-B","-X","utf8","-c",cmd],cwd=folder,
                                input=json.dumps(items),text=True,encoding="utf-8",capture_output=True,timeout=120)
        if result.returncode:
            raise RuntimeError(result.stderr)
        return json.loads(result.stdout)


def development():
    """Return condition labels only for the earlier routing benchmark."""
    items, gold = [], []
    for name in ("development","challenge","heldout"):
        cases, keys = inputs(name)
        refs = targets(name)
        for item,(key,group,lookup) in zip(cases,keys,strict=True):
            items.append(item)
            gold.append(dict(id=name+"-"+key,group=group if name=="heldout" else name,
                             topic="",tree=refs.get(lookup),task=""))
    for r in read(DATA/"clarifications.csv","clarifications"):
        items.append((r["original_statement"],{}))
        gold.append(dict(id=r["record_id"],group="routing",topic=TOPICS[r["source_context_id"]],
                         tree=None,task=""))
    return items,gold


def score(predictions, items, gold):
    rows = []
    for p in predictions:
        i = p["position"]
        g = gold[i]
        outcome, q, d = "unscored","",""
        if g["tree"]:
            outcome = "no_output"
            if p["tree"]:
                a,b = canonical(p["tree"]),canonical(g["tree"])
                outcome = "match" if a==b else "inconclusive"
                qs,ds = signatures(a)
                rq,rd = signatures(b)
                q,d = str(qs==rq),str(ds==rd)
        rows.append(dict(id=g["id"],group=g["group"],english=items[i][0],expected_topic=g["topic"],
                         expected_task=g["task"],match=outcome,quantifiers=q,domains=d,
                         **{k:v for k,v in p.items() if k in SCHEMAS["phase25"].split()}))
    return rows


def routing(rows,field):
    labeled = [r for r in rows if r["expected_topic"]]
    needed = [r for r in labeled if r["expected_topic"]!="clear"]
    clear = len(labeled)-len(needed)
    hits = sum(r[field]==r["expected_topic"] for r in needed)
    requested = sum(r[field]!="clear" for r in labeled)
    false_alarm = sum(r[field]!="clear" and r["expected_topic"]=="clear" for r in labeled)
    return dict(needed=len(needed),right_topic=hits,requested=requested,clear=clear,
                false_alarms=false_alarm,wrong_topic=requested-hits-false_alarm,
                missed=len(needed)-requested+false_alarm)


def summarize(rows):
    reference = [r for r in rows if r["match"]!="unscored"]
    tasks = [r for r in rows if r["expected_task"]]
    return dict(total=len(rows),status=Counter(r["status"] for r in rows),
                scorable=len(reference),outcome=Counter(r["match"] for r in reference),
                quantifiers=sum(r["quantifiers"]=="True" for r in reference),
                domains=sum(r["domains"]=="True" for r in reference),
                task_agreement=sum(r["task"]==r["expected_task"] for r in tasks),tasks=len(tasks),
                routing=routing(rows,"topic"),lexical=routing(rows,"lexical"),
                mean_us=round(statistics.mean(r["median_ns"] for r in rows)/1000,2))


def metrics(rows):
    return {g:{engine:summarize([r for r in rows if r["engine"]==engine and (g=="total" or r["group"]==g)])
               for engine in ("stage1","stage25")} for g in ["total",*sorted({r["group"] for r in rows})]}


def run(name, folder):
    verify_previous()
    if name=="development":
        items, gold = development()
        model = fit(training())
    else:
        require(version()==load(OUT/"freeze.json")["files"],"Phase 2.5 engine drift")
        model = load(OUT/"classifier.json")
        require(digest(OUT/"classifier.json")==load(OUT/"freeze.json")["model"],"Model drift")
        for file,checksum in load(OUT/"fresh_lock.json").items():
            require(digest(OUT/file)==checksum,"Held-out release drift")
        prompts = load(OUT/"fresh_inputs.json")
        items = [(r["text"],r["context"]) for r in prompts]
    folder.mkdir(parents=True,exist_ok=False)
    store(folder/"predictions.json",worker(items,model))
    store(folder/"run.json",dict(files=version(),python=sys.version,platform=platform.platform(),
                                 predictions=digest(folder/"predictions.json")))
    if name=="fresh":
        gold = load(OUT/"fresh_gold.json")
        require([r["id"] for r in prompts]==[g["id"] for g in gold],"Answer key ordering")
    results = score(load(folder/"predictions.json"),items,gold)
    write(folder/"results.csv","phase25",results)
    report = metrics(results)
    store(folder/"metrics.json",report)
    print(report["total"])


def freeze():
    verify_previous()
    require(load(OUT/"development/run.json")["files"]==version(),"Rerun development first")
    store(OUT/"classifier.json",fit(training()))
    store(OUT/"freeze.json",dict(files=version(),model=digest(OUT/"classifier.json"),
                               development=digest(OUT/"development/predictions.json")))


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("action",choices=["development","freeze","fresh"])
    p.add_argument("--output",type=Path)
    args=p.parse_args()
    if args.action=="freeze":
        freeze()
    else:
        run(args.action,args.output or OUT/args.action)
