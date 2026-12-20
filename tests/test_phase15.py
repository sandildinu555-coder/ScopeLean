import json
import shutil
from collections import Counter

import pytest

from scripts.check_data_leakage import (LOCK, audit, external_check, hashes, isolation,
                                        near_duplicates, source_aliases)
from scripts.datasets import DATA, read
from scripts.create_splits import bundle
from scripts.freeze_mathdb import COMMIT
from scripts.generate_mathematics import generate, save
from scripts.generate_mutations import generate as mutations
from scripts.math_structure import canonical, encode, latex, render, validate
from scripts.validate_mathematics import compile_core, verify, readback, lower


def table(name):
    return read(DATA / f"{name}.csv", name)


def test_archive_and_vocabulary():
    for name, size in [("vocabulary", 215), ("basic_mathematics", 10),
                       ("semantic_errors", 15), ("sources", 12), ("olympiad", 2)]:
        old = read(DATA / "reference/phase1" / f"{name}.csv", name)
        assert len(old) == size
        key = next(iter(old[0]))
        assert [r[key] for r in old] == [r[key] for r in table(name)[:size]]
    vocab = table("vocabulary")
    assert 300 <= len(vocab) <= 500
    for phrase, symbols in [("any", {"∀", "∃"}), ("positive", {"> 0"}),
                            ("nonnegative", {"≥ 0"}), ("there exists exactly one", {"∃!"})]:
        assert {r["mathematical_symbol"] for r in vocab if r["english_phrase"] == phrase} == symbols
    assert all(r["counterexample"] for r in read(DATA / "vocabulary_contrasts.csv", "contrast"))


@pytest.mark.parametrize("tree", [
    ["all", "x", "Nat", ["=", "x", "y"]],
    ["some", "x", "Int", ["all", "x", "Int", ["=", "x", 0]]],
    ["all", "x", "Real", ["some", "y", "Rat", ["<", "x", "y"]]],
    ["all", "x", "Fake", ["=", "x", 0]],
    ["some", "a", "Seq", ["all", "n", "Int", ["=", ["apply", "a", "n"], 1]]],
    ["some", "x", "Nat", ["if", "x", ["=", "x", 1]]],
    ["all", "x", "Int", ["=", ["^", "x", "x"], 1]],
    ["all", "x", "Int", ["invalid", "x", 0]],
    ["all", "x", "Int", ["+", "x", 1]],
    ["all", "x", "Int", ["=", "x"]],
    ["all", "x; #eval 1", "Nat", ["=", 0, 0]],
])
def test_type_and_scope_failures(tree):
    with pytest.raises(ValueError):
        validate(tree)


def test_order_and_alpha():
    t = ["all", "x", "Real", ["some", "y", "Real", [">", "y", "x"]]]
    u = ["some", "y", "Real", ["all", "x", "Real", [">", "y", "x"]]]
    v = ["all", "n", "Real", ["some", "z", "Real", [">", "z", "n"]]]
    assert canonical(t) == canonical(v) != canonical(u)
    assert render(t, True) == "(∀ x : Real, (∃ y : Real, (y > x)))"
    assert render(u) == "(∃ y : ℝ, (∀ x : ℝ, (y > x)))"
    assert json.loads(encode(validate(t))) == t
    assert r"\forall" in latex(t)


def test_positive_domains():
    for q, op in [("all", "→"), ("some", "∧")]:
        tree = [q, "x", "Pos", ["=", "x", 1]]
        assert f"((x > 0) {op} (x = 1))" in render(tree, True)


def test_configurable_repeatable(tmp_path):
    kwargs = dict(count=6, domains=["Nat", "Int"], depth=1,
                  operators={"all", "some", "=", "<", "≥"}, paraphrases=2)
    r = generate(seed=1, **kwargs)
    assert r == generate(seed=1, **kwargs) != generate(seed=2, **kwargs)
    assert len(r) == 12 and all(i["quantifier_depth"] == 1 for i in r)
    with pytest.raises(ValueError, match="only"):
        generate(count=9999)
    save(tmp_path, generate())
    for path in tmp_path.rglob("*.csv"):
        assert path.read_bytes() == (DATA / path.relative_to(tmp_path)).read_bytes()


def test_maps():
    rows = generate(count=12, paraphrases=1, domains=["Seq", "Func"])
    assert all(r["difficulty"] == 5 for r in rows)
    assert {r["mathematical_domain"] for r in rows} == {"Seq", "Func"}


def test_mutation_trace():
    pairs = mutations()
    assert set(Counter(p["mutation_type"] for p in pairs).values()) == {8}
    assert len({(p["original_ast"], p["mutated_ast"]) for p in pairs}) == 120
    by_id = {p["mutation_id"]: p for p in pairs}
    for r in table("semantic_errors")[15:]:
        p = by_id[r["error_id"]]
        assert (r["correct_lean"], r["incorrect_lean"]) == (p["original_lean"], p["mutated_lean"])
        assert r["split"] == p["split"]
    for p in pairs:
        assert p["original_ast"] != p["mutated_ast"]
        if p["semantic_relationship"] == "verified_inequivalent":
            n = json.loads(p["original_ast"])[3][2][2]
            assert 0 < 1 < 2 <= n and p["counterexample_if_available"]


def test_split_and_lock():
    result = audit()
    assert result["structures"] == 160 and result["families"] == 32
    assert result["external"] == 30 and not result["near_matches"]
    assert hashes() == json.loads(LOCK.read_text())
    assert len(read(DATA / "reference/review_sample.csv", "synthetic_mathematics")) == 28


def test_reject_leakage():
    rows = generate()
    with pytest.raises(ValueError, match="Duplicate"):
        isolation(rows + rows[:1], [])
    test = next(r for r in rows if r["split"] == "testing")
    with pytest.raises(ValueError, match="Reserved"):
        isolation([dict(test, split="training")], [])
    train = next(r for r in rows if r["split"] == "training")
    with pytest.raises(ValueError, match="identity"):
        isolation([train, dict(test, template_id=train["template_id"])], [])
    with pytest.raises(ValueError, match="Mutation leakage"):
        isolation(rows, [dict(mutations()[0], mutated_ast=train["structured_ast"])])
    assert near_duplicates([train, dict(train, split="testing")])
    refs = read(DATA / "reference/mathdb_holdout.csv", "external")
    assert all(r["reference_commit"] == COMMIT for r in refs)
    with pytest.raises(ValueError, match="overlap"):
        external_check(refs, [{"source_locator": refs[0]["source_locator"]}])
    assert source_aliases({"source_locator":"Archive/Imo/Imo2020Q2.lean"}) == source_aliases(
        {"competition":"IMO", "year":"2020", "problem_number":"2"})


def test_clarification_scopes():
    conventions = {}
    rows = table("clarifications")
    assert len(rows) == 50
    for r in rows:
        if r["ambiguity_type"] == "unsupported_syntax":
            assert not r["clarification_question"] and r["resolved_mathematics"]
            assert r["expected_response_type"] == "no_question"
        else:
            assert r["ambiguity_type"] in {"missing_context", "ambiguity"}
            assert r["clarification_question"].endswith("?") and not r["resolved_mathematics"]
            assert r["candidate_interpretation_1"] != r["candidate_interpretation_2"]
        if r["reusable_clarification"] == "true":
            assert r["applicable_scope"] == "source"
            q = r["clarification_question"]
            assert conventions.setdefault(r["source_context_id"], q) == q
    assert len(conventions) == 8


def test_generated_release():
    rows, pairs = verify()
    assert len(rows) == 1280 and len(pairs) == 120


def test_readback_detects_guard_change():
    tree = ["some", "x", "Pos", ["=", "x", 3]]
    assert readback(render(tree, True)) == lower(tree)
    assert readback(render(tree, True).replace("∧", "→")) != lower(tree)
    with pytest.raises(ValueError):
        readback(render(tree, True) + " #eval 1")


def test_blind_export(tmp_path):
    root = tmp_path / "bundle"
    bundle(root)
    train = read(root / "fit/train.csv", "synthetic_mathematics")
    assert len(train) == 880 and all(r["split"] == "training" for r in train)
    inputs = [text for p in (root / "infer").glob("*.json")
              for text in json.loads(p.read_text(encoding="utf-8"))]
    assert len(inputs) == 425
    assert set(inputs).isdisjoint(r["english_statement"] for r in train)
    assert all(isinstance(t, str) and " : " not in t for t in inputs)


@pytest.mark.skipif(not shutil.which("lean"), reason="Lean unavailable")
def test_core_elaboration():
    result = compile_core(*verify())
    assert not result["failed"] and len(result["passed"]) == 328
