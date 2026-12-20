"""Release integrity, separation and interface tests for the second Stage 1 engine."""
from collections import Counter
from http.client import HTTPConnection
import json
import threading

import pytest

from scripts.phase25 import (OUT, DATA, canonical, development, digest, fit, load, metrics, read,
                             score, training, version, worker)
from scripts.check_data_leakage import near_duplicates
from scripts.p25_followup import trials
from scripts.stage1_ui import server


def test_protocol():
    frozen = load(OUT/"freeze.json")
    assert version()==frozen["files"]
    assert digest(OUT/"classifier.json")==frozen["model"]
    assert digest(OUT/"development/predictions.json")==frozen["development"]
    assert fit(training()) == load(OUT/"classifier.json")
    for name,checksum in load(OUT/"fresh_lock.json").items():
        assert digest(OUT/name)==checksum


def test_new_inputs_and_targets():
    old,refs=development()
    prior=read(DATA/"synthetic_mathematics.csv","synthetic_mathematics")
    words=[t for t,_ in old]+[r["english_statement"] for r in prior]
    words.extend(r["english_statement"] for r in read(DATA/"basic_mathematics.csv","basic_mathematics"))
    prompts=load(OUT/"fresh_inputs.json")
    targets=load(OUT/"fresh_gold.json")
    assert len(prompts)==len({p["text"] for p in prompts})==len({p["id"] for p in prompts})
    assert [r["id"] for r in targets]==[p["id"] for p in prompts]
    assert all(set(p)=={"id","text","context"} for p in prompts)
    rows=[dict(split="prior",record_id=str(i),english_statement=s) for i,s in enumerate(words)]
    rows.extend(dict(split="fresh",record_id=p["id"],english_statement=p["text"]) for p in prompts)
    assert not near_duplicates(rows)
    old_trees={str(canonical(r["tree"])) for r in refs if r["tree"]}
    old_trees.update(str(canonical(json.loads(r["structured_ast"]))) for r in prior)
    paired=Counter(str(canonical(r["tree"])) for r in targets if r["tree"])
    assert len(paired)==20 and set(paired.values())=={2}
    assert set(paired).isdisjoint(old_trees)


@pytest.mark.parametrize("name",["development","fresh"])
def test_recompute(name):
    if name=="development":
        items,gold=development()
    else:
        items=[(r["text"],r["context"]) for r in load(OUT/"fresh_inputs.json")]
        gold=load(OUT/"fresh_gold.json")
    folder=OUT/name
    meta=load(folder/"run.json")
    assert meta["files"]==version()
    assert meta["predictions"]==digest(folder/"predictions.json")
    pred=load(folder/"predictions.json")
    assert len(pred)==len({(p["position"],p["engine"]) for p in pred})==2*len(items)
    results=score(pred,items,gold)
    assert metrics(results)==load(folder/"metrics.json")
    assert [dict(r,median_ns=str(r["median_ns"])) for r in results]==read(folder/"results.csv","phase25")
    if name=="fresh":
        replay=worker(items,load(OUT/"classifier.json"))
        for row,saved in zip(replay,pred,strict=True):
            assert dict(row,median_ns=saved["median_ns"])==saved


def test_simulated_trials():
    assert [dict(r,answer=str(r["answer"])) for r in trials()]==read(
        OUT/"simulated_followup.csv","followup25")


def test_inspector_comparison():
    with server() as app:
        thread=threading.Thread(target=app.serve_forever,daemon=True)
        thread.start()
        def submit(text,engine="stage25",**context):
            conn=HTTPConnection("127.0.0.1",app.server_port,timeout=5)
            try:
                payload=json.dumps(dict(statement=text,engine=engine,context=context))
                conn.request("POST","/translate",payload,{"Content-Type":"application/json"})
                res=conn.getresponse()
                assert res.status==200
                return json.loads(res.read())
            finally:
                conn.close()
        try:
            text="A single integer c can be fixed so that each integer h does not exceed c."
            assert submit(text,"stage1")["status"]=="unsupported"
            assert submit(text)["normalized_english"]
            text="A real number b works for every real x, x < b."
            assert submit(text)["clarification_topic"]=="dependency"
            assert submit(text,dependency="uniform")["ast"]["operator"]=="some"
            assert submit(text,dependency="per_input")["ast"]["operator"]=="all"
        finally:
            app.shutdown()
            thread.join()
