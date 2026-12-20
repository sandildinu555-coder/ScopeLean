"""Check the frozen experiment independently of fresh wall-clock measurements."""
from collections import Counter
from http.client import HTTPConnection
import json
import threading

import pytest

from scripts.phase2_benchmark import (OUT, canonical, digest, inputs, parse_formula,
                                      read, revision, score,
                                      summarize, targets)
from scripts.stage1_ui import server


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_normalization_preserves_scope_and_assumptions():
    a = parse_formula("∀ n : ℕ, 2 < n → a n ≠ 0")
    b = parse_formula("∀ k : ℕ, k > 2 → a(k) ≠ 0")
    assert canonical(a) == canonical(b)
    assert canonical(a) != canonical(parse_formula("∀ k : ℕ, a(k) ≠ 0"))
    assert canonical(parse_formula("∀ k : ℕ, ∃ m : ℕ, k < m")) != canonical(
        parse_formula("∃ m : ℕ, ∀ k : ℕ, k < m"))


@pytest.mark.parametrize("name", ["development", "heldout", "challenge"])
def test_frozen_run(name):
    folder = OUT/name
    meta = load(folder/"run.json")
    assert meta["files"] == revision() == load(OUT/"freeze.json")["files"]
    assert digest(folder/"predictions.json") == meta["predictions_sha256"]
    items, labels = inputs(name)
    predictions = load(folder/"predictions.json")
    assert len(predictions) == 2*len(items)
    assert len({(r["position"], r["engine"]) for r in predictions}) == len(predictions)
    for row in predictions:
        assert (row["text"],row["context"]) == items[row["position"]]
    rows = score(predictions,labels,targets(name))
    assert [dict(r,median_ns=str(r["median_ns"])) for r in rows] == read(folder/"results.csv","measurements")
    for group, metrics in load(folder/"metrics.json").items():
        for engine, summary in metrics.items():
            assert summary == summarize([r for r in rows if r["engine"]==engine and
                                          (group=="total" or group==r["group"])])


def test_fresh_challenge():
    for name, checksum in load(OUT/"challenge_lock.json").items():
        assert digest(OUT/name) == checksum
    challenge = Counter(str(canonical(t)) for t in targets("challenge").values())
    assert len(challenge) == 12 and set(challenge.values()) == {2}
    from scripts.datasets import DATA
    old = read(DATA/"synthetic_mathematics.csv","synthetic_mathematics")
    assert all(str(canonical(json.loads(r["structured_ast"]))) not in challenge for r in old)


@pytest.fixture
def inspector():
    with server() as app:
        thread = threading.Thread(target=app.serve_forever, daemon=True)
        thread.start()
        def call(path, data=None, origin=None):
            conn = HTTPConnection("127.0.0.1",app.server_port,timeout=4)
            try:
                headers = {"Content-Type":"application/json"}
                if origin:
                    headers["Origin"] = origin
                if data is None:
                    conn.request("GET",path,headers=headers)
                else:
                    conn.request("POST",path,json.dumps(data),headers)
                res = conn.getresponse()
                return res.status,res.read().decode()
            finally:
                conn.close()
        try:
            yield call
        finally:
            app.shutdown()
            thread.join()


def test_ui_round_trip(inspector):
    for path in ["/","/style.css","/app.js"]:
        assert inspector(path)[0] == 200
    data = {"statement":"No term is zero.","context":{"sequence_domain":"Int"}}
    q = json.loads(inspector("/translate",data)[1])
    assert q["status"] == "clarify" and q["question"] and not q["ast"]
    data["context"]["sequence_start"] = 1
    r = json.loads(inspector("/translate",data)[1])
    assert r["status"] == "translated" and "→" in r["mathematics"]
    assert r["ast"]["operator"] == "all"
    assert inspector("/translate",data,origin="https://example.org")[0] == 403
    assert inspector("/translate",{"statement":"x", "context":{"natural_start":-1}})[0] == 400
    assert inspector("/data/reference/mathdb_holdout.csv")[0] == 404
