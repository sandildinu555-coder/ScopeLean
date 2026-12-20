import hashlib
import json
import shutil
from collections import Counter

import pytest

from scripts.check_refinements import check
from scripts.datasets import DATA, read
from scripts.refine_review import build, evaluate, simplify

REVIEW = DATA / "review_2"
MASTER = read(DATA / "synthetic_mathematics.csv", "synthetic_mathematics")
SAMPLE = read(REVIEW / "review_sample_2.csv", "review2")


def test_review_reproduces(tmp_path):
    target = tmp_path / "repeat"
    build(target)
    manifest = json.loads((REVIEW / "manifest.json").read_text())
    assert manifest == json.loads((target / "manifest.json").read_text())
    for name, digest in manifest["files"].items():
        assert hashlib.sha256((REVIEW / name).read_bytes()).hexdigest() == digest
    with pytest.raises(FileExistsError):
        build(target)


def test_sample_balance_and_sources():
    original = {r["record_id"]: r for r in MASTER}
    first = read(DATA / "reference/review_sample.csv", "synthetic_mathematics")
    selected = [original[r["record_id"]] for r in SAMPLE]
    trees = {r["structured_ast"] for r in selected}
    assert len(SAMPLE) == len(trees) == 32
    assert trees.isdisjoint(r["structured_ast"] for r in first)
    counts = Counter((r["template_id"][-1], json.loads(r["structured_ast"])[0]) for r in selected)
    assert counts == {(str(i), q): 2 for i in range(8) for q in ("all", "some")}
    def strata(group):
        return {(r["split"], r["difficulty"], r["mathematical_domain"]) for r in group}
    assert strata(selected) == strata(MASTER)
    for r, s in zip(SAMPLE, selected):
        assert r["template_index"] == s["template_id"][-1]
        assert r["original_english"] == s["english_statement"]
        assert r["mathematical_statement"] == s["mathematical_statement"]
        assert r["lean_statement"] == s["lean_statement"]
        assert not r["reviewer_decision"] and not r["reviewer_notes"]


def test_conventions_and_warnings():
    wording = read(REVIEW / "wording.csv", "wording")
    assert len({r["refined_english"] for r in wording}) == len(MASTER)
    notes = {r["structure_id"]: r for r in read(REVIEW / "mathematical_notes.csv", "assessment")}
    assert len(notes) == 160
    for source, r in zip(MASTER, wording, strict=True):
        tree = json.loads(source["structured_ast"])
        assert source["record_id"] == r["record_id"] and source["split"] == r["split"]
        assert ("include zero" in r["context"]) == (tree[2] == "Nat")
        assert ("both" in r["context"]) == (tree[3][0] == "or")
        if source["split"] == "testing":
            assert "such that every" in r["refined_english"]
        note = notes[r["record_id"].split("-")[0]]
        assert note["evidence"] and bool(note["validity_warning"]) == (note["truth_assessment"] == "false")
        assert note["truth_assessment"] in {"true", "false"}
        if note["simplified_ast"]:
            assert simplify(tree)[1] == json.loads(note["simplified_ast"])
            assert tree == json.loads(source["structured_ast"])
            assert note["redundancy"] and note["simplified_lean"] != source["lean_statement"]
    assert notes["S09e86fb9db578e6a"]["simplified_lean"].count("x > 0") == 1
    assert notes["S2cf09ee164e7e24b"]["validity_warning"]
    assert not notes["S09d45dfe180dea65"]["simplified_ast"]


def test_disjunction_contrasts():
    cases = read(REVIEW / "connective_cases.csv", "logic_cases")
    assert len(cases) == 20
    probes = {"gap-inclusive": [1,5], "overlap-inclusive": [1,2,3,4,5],
              "overlap-exclusive": [1,4,5], "overlap-conjunction": [2,3]}
    for case in cases:
        body = json.loads(case["structured_ast"])[3]
        assert [x for x in range(1,6) if evaluate(body, x)] == probes[case["case_id"].split("-",1)[1]]
        assert case["split"] == "diagnostic"


def test_blank_review_sheet():
    html = (REVIEW / "review.html").read_text(encoding="utf-8")
    data = json.loads(html.split('id="data">')[1].split("</script>")[0])
    assert [{k: str(v) for k,v in row.items()} for row in data] == SAMPLE


@pytest.mark.skipif(not shutil.which("lean"), reason="Lean unavailable")
def test_refinement_equivalences():
    assert check() == (8, 12)
