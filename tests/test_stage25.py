import pytest

from stage25 import translate, Context
from scripts.phase2_benchmark import canonical
from scripts.phase25 import verify_previous


def parse(text, **ctx):
    result = translate(text,Context(**ctx))
    assert result.ast, result.json()
    return result.ast.prefix()


def test_previous():
    verify_previous()


@pytest.mark.parametrize("a,b",[
    ("A single integer c can be fixed so that each integer h does not exceed c.",
     "There exists an integer c such that every integer h, h ≤ c"),
    ("Any integer k above six must exceed two", "For every integer z, z > 6 implies z > 2"),
    ("Any rational squared is nonnegative.", "Every rational x, x ^ 2 ≥ 0"),
    ("The equation n + 3 = 8 has a unique integer solution.", "There exists exactly one integer n, n + 3 = 8"),
    ("Any pair of integers has a common strict upper bound in the integers.",
     "For each integer x, for every integer y, some integer z, z > x and z > y"),
    ("Some real lies strictly between one and four.", "There exists a real t, t > 1 and t < 4"),
    ("Every integer is at most three or at least seven.","Every integer x, x ≤ 3 or x ≥ 7"),
    ("The square of every negative real number is positive.", "For every real t, if t < 0, then t² > 0"),
    ("Every integer n satisfies exactly one of the inequalities n > 2 and n < 5.",
     "For each integer n, n > 2 or n < 5, but not both"),
])
def test_paraphrases(a,b):
    assert canonical(parse(a)) == canonical(parse(b))


@pytest.mark.parametrize("text,topic",[
    ("Evaluate tan(45).","angle_unit"),
    ("How many edges can join two vertices?","parallel_edges"),
    ("Compare log 8 and two.","log_base"),
    ("Find twice a number plus one.","grouping"),
    ("All of the entries are not positive.","negation"),
    ("Is the list 1,1,2 increasing?","increasing"),
    ("For real x simplify x divided by x.","division"),
    ("Every b term is prime.","sequence_start"),
    ("Solve x² = −1.","default_domain"),
    ("Each natural has a natural predecessor.","natural_start"),
    ("A tutor is assigned to every student.","dependency"),
    ("Select a red or square tile.","alternatives"),
])
def test_issue_before_grammar(text,topic):
    result = translate(text)
    assert result.topic == topic and result.issue.question and result.ast is None


@pytest.mark.parametrize("text",[
    "Evaluate cos(60 degrees).", "Find log base 2 of 8.", "Is this sequence strictly increasing at every index?",
    "How many edges join two vertices in a simple graph?", "Find the reciprocal of a nonzero real number.",
])
def test_explicit_information_does_not_require_a_question(text):
    assert translate(text).json()["status"] == "unsupported"


def test_two_scope_choices():
    text="A real number b works for every real x, x < b"
    assert translate(text).topic=="dependency"
    fixed=translate(text,Context(dependency="uniform")).ast
    per_input=translate(text,Context(dependency="per_input")).ast
    assert fixed.operator=="some" and fixed.permitted_dependencies==()
    assert per_input.operator=="all" and per_input.args[0].permitted_dependencies==("x",)


def test_interval_context():
    text="Find a rational number r between three and seven"
    assert translate(text).topic=="endpoints"
    assert parse(text,endpoints="open")[3][1][0]==">"
    assert parse(text,endpoints="closed")[3][1][0]=="≥"
    assert translate("Some integer lies strictly between 2 and 6 inclusive").issue.kind=="context_conflict"


def test_sequence_changes_with_context():
    text="Every term of a is nonzero."
    assert translate(text).topic=="sequence_start"
    assert translate(text,Context(sequence_start=1)).topic=="sequence_domain"
    for start,op in [(0,"≠"),(1,"if")]:
        assert parse(text,sequence_start=start,sequence_domain="Real")[3][0]==op


def test_answers_do_not_authorize_unrelated_syntax():
    assert translate("Calculate sin(45)",Context(angle_unit="degrees")).json()["status"]=="unsupported"
    with pytest.raises(ValueError):
        Context(angle_unit="other")
    assert translate("For each real x, x = x; #eval 1").ast is None
