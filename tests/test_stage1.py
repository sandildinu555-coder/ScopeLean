import json

import pytest

from stage1 import Context, translate


def tree(text, **settings):
    r = translate(text, Context(**settings))
    assert r.ast, r.json()
    return r.ast


def test_dependency_order():
    t = tree("For each rational number z, there exists a rational number w such that w > z")
    assert t.args[0].permitted_dependencies == ("z",)
    assert t.args[0].args[0].args[0].sort == "Rat"
    u = tree("There exists a rational number w such that every rational number z is less than w")
    assert u.permitted_dependencies == ()
    assert u.prefix() == ["some","w","Rat",["all","z","Rat",["<","z","w"]]]
    v = tree("For each integer k, for every integer N, there is an integer i, i > N and i > k")
    assert v.args[0].args[0].permitted_dependencies == ("k","N")


def test_context_and_restrictions():
    text = "For any number p, p = p"
    assert translate(text).issue.kind == "missing_context"
    assert tree(text, default_domain="Int").domain == "Int"
    assert translate("For every natural n, n > 1").issue.question
    assert tree("Some natural n, n = 0", natural_start=1).args[0].operator == "and"
    assert tree("For every natural n, n = 0", natural_start=1).args[0].operator == "if"
    assert translate("Every natural number (zero included) x, x = x", Context(natural_start=1)).issue.kind == "context_conflict"
    assert tree("There is a positive real x, x < 2").args[0].operator == "and"
    assert tree("Every nonzero rational x, x² > 0").args[0].operator == "if"
    assert tree("There is exactly one integer x such that x = 2").operator == "unique"


@pytest.mark.parametrize("text,task,op", [
    ("Show that every integer x, x² ≥ 0","proof","all"),
    ("Find a real number x such that x > 2","witness","some"),
    ("Determine all integers n such that n > 2","solutions","solutions"),
    ("Decide whether there exists an integer i, i > 5","decision","some"),
    ("Some rational lies strictly between one and four","proposition","some"),
    ("The integers have no greatest element","proposition","not"),
    ("Every integer has a larger integer","proposition","all"),
    ("The open interval (1,4) contains a rational number","proposition","some"),
    ("The square of a real number is nonnegative","proposition","all")])
def test_task_and_implicit(text, task, op):
    r = translate(text)
    assert r.task == task and r.ast and r.ast.operator == op, r.json()


def test_connective_direction_and_scope():
    def body(p):
        return tree("For any integer x, "+p).prefix()[3]
    assert body("x > 2 only if x > 0") == body("x > 0 whenever x > 2") == body("if x > 2, then x > 0")
    assert body("x > 0 is necessary for x > 2") == body("x > 2 is sufficient for x > 0")
    assert body("x > 2 or x < 7")[0] == "or"
    assert body("either x > 2 or x < 7, but not both")[0] == "xor"
    assert body("x > 2 if and only if x > 0")[0] == "iff"
    assert body("x + 2 * x = 4")[1] == ["+","x",["*",2,"x"]]
    assert body("(x + 2) * x = 4")[1] == ["*",["+","x",2],"x"]
    assert body("twice x exceeds five") == [">",["*",2,"x"],5]
    assert body("x is strictly between 1 and 3")[0] == "and"


@pytest.mark.parametrize("text,category", [
    ("For every integer x, y > x","missing_context"),
    ("Every integer x, some integer x, x > 0","binding_conflict"),
    ("Every integer x, some rational y, x > y","type_conflict"),
    ("Every integer x, x > 1 or x < 4 and x > 0","ambiguity"),
    ("For all real x, x is between 1 and 4","ambiguity"),
    ("Every rational number x, sin(x) ≤ 1","unsupported_syntax"),
    ("Define a continuous function","unsupported_syntax"),
    ("For all real x, x=x; #eval 1","unsupported_syntax")])
def test_issues(text, category):
    r = translate(text)
    assert not r.ast and r.issue.kind == category
    assert bool(r.issue.question) == (category != "unsupported_syntax")


def test_sequence_scope():
    s = "No term of the sequence is zero."
    assert translate(s, Context(sequence_domain="Int")).issue.question
    t = tree(s, sequence_domain="Int", sequence_start=1)
    assert t.prefix()[3][0] == "if"
    assert t.args[0].args[1].args[0].sort == "Int"
    assert tree(s, sequence_domain="Int", sequence_start=0).prefix()[3][0] == "≠"
    assert translate("For every integer i, a(i) = 0", Context(sequence_domain="Int")).issue.kind == "type_conflict"


def test_diagnostics_separate():
    result = translate("For each natural x, if x ≥ 0, then x² > 0", Context(natural_start=0))
    data = result.json()
    assert "→" in data["mathematics"] and "→" not in data["diagnostics"]["optional_simplification"]
    assert "x = 0" in data["diagnostics"]["validity_warning"]
    assert json.loads(json.dumps(data)) == data


def test_leading_assumption_and_interval():
    r = translate("Let m be an integer. Show that m² ≥ 0.")
    assert r.task == "proof" and r.ast.prefix() == ["all","m","Int",["≥",["^","m",2],0]]
    assert tree("There is a real number strictly between one and four").args[0].operator == "and"
