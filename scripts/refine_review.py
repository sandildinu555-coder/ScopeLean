"""Build an additive review edition from the frozen synthetic release."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
import operator
from pathlib import Path
import random

from scripts.check_data_leakage import LOCK, hashes
from scripts.datasets import DATA, ROOT, SCHEMAS, read, write
from scripts.generate_mathematics import SOME, WORDS
from scripts.math_structure import DOMAINS, encode, render, validate
from scripts.validate import require
from scripts.validate_mathematics import lower, readback

SEED = 152
SCHEMAS.update({
    "wording": "record_id split refined_english context change",
    "assessment": "structure_id truth_assessment validity_warning evidence redundancy simplified_ast simplified_math simplified_lean",
    "review2": ("review_number record_id template_index split difficulty mathematical_domain "
                "original_english refined_english context mathematical_statement lean_statement "
                "lean_status truth_assessment validity_warning evidence redundancy simplified_math "
                "simplified_lean reviewer_decision reviewer_notes"),
    "logic_cases": ("case_id domain english connective structured_ast mathematics lean "
                    "accepted_probe rejected_probe split verification_status"),
})
OPERATIONS = {"+": operator.add, "*": operator.mul, "^": operator.pow, "=": operator.eq,
              "≠": operator.ne, ">": operator.gt, "<": operator.lt, "≥": operator.ge,
              "≤": operator.le, "and": operator.and_, "or": operator.or_,
              "if": lambda p, q: not p or q}


def evaluate(expr, x):
    """Exact integer probes for these polynomial predicates in all five domains."""
    if expr == "x":
        return x
    if type(expr) is int:
        return expr
    if expr[0] == "not":
        return not evaluate(expr[1], x)
    op, left, right = expr
    return OPERATIONS[op](evaluate(left, x), evaluate(right, x))


def assess(tree):
    """Give explicit arguments for this finite grammar. Absence of a probe proves nothing."""
    q, _, d, body = tree
    floor = {"Nat": 0, "Pos": 1}.get(d)
    if body[0] in ("some", "all"):
        relation = body[3][0]
        if q == "all":
            if relation == "<" and floor is not None:
                return False, f"At x = {floor}, the domain has no smaller y."
            witness = {">": "x + 1", "<": "x − 1"}.get(relation, "x")
            return True, f"For each x choose y = {witness}."
        if relation in ("<", ">"):
            return False, "For any proposed x, choose y = x. Strict inequality fails."
        if relation == "≥" and floor is not None:
            return True, f"The least allowed value x = {floor} works for every y."
        y = "x − 1" if relation == "≥" else "x + 1"
        return False, f"For each proposed x, y = {y} violates the requirement."

    for x in (0, 1, 2, 3, 4, -1):
        if floor is not None and x < floor:
            continue
        if evaluate(body, x) == (q == "some"):
            return q == "some", ("Witness" if q == "some" else "Counterexample") + f" x = {x}."
    if q == "all" and body == ["≥", "x", 1] and d == "Pos":
        return True, "Every positive natural is at least one."
    if q == "all" and body[0] == "if":
        guard, conclusion = body[1:]
        positive = guard == [">", "x", 0] or d == "Pos"
        if conclusion == [">", ["^", "x", 2], 0] and (positive or guard == ["≠", "x", 0]):
            return True, "The input is nonzero, so its square is positive."
        if conclusion == ["≠", ["+", "x", 1], 0] and (
                positive or floor is not None or guard == ["≥", "x", 0]):
            return True, "The input is nonnegative, so adding one gives a positive number."
    return None, "No argument supplied."


def simplify(tree):
    """Only drop a premise implied by the binder. Never edit the source tree."""
    q, x, d, body = tree
    if q == "all" and body[0] == "if":
        guard = body[1]
        reason = ""
        if d == "Pos" and guard == [">", x, 0]:
            reason = "Positivity is stated twice."
        elif d == "Pos" and guard in (["≠", x, 0], ["≥", x, 0]):
            reason = "Positivity already implies this premise."
        elif d == "Nat" and guard == ["≥", x, 0]:
            reason = "Every natural is nonnegative."
        if reason:
            return reason, validate([q, x, d, body[2]])
    return "", None


def assessment(key, tree):
    truth, evidence = assess(tree)
    reason, simple = simplify(tree)
    if simple:
        require(readback(render(simple, True)) == lower(simple), "Simplified guard drift")
    return dict(structure_id=key, truth_assessment={True:"true", False:"false", None:"unknown"}[truth],
                validity_warning="False proposition" if truth is False else "", evidence=evidence,
                redundancy=reason, simplified_ast=encode(simple) if simple else "",
                simplified_math=render(simple) if simple else "",
                simplified_lean=render(simple, True) if simple else "")


def wording(row, tree):
    q, x, d, body = tree
    text = row["english_statement"]
    edits, context = [], []
    if q == "some" and body[0] == "all":
        # Keep the original outer template. Name the fixed witness before introducing y.
        i = int(row["template_id"].split("-")[-1])
        lead = SOME[i]
        if d == "Int" and lead.endswith(" a"):
            lead += "n"
        noun = DOMAINS[d]
        relation = body[3][0]
        predicate = f"every {noun} y {WORDS[relation]} {x}"
        text = f"{lead.capitalize()} {noun} {x} such that {predicate}."
        edits.append("fixed witness")
    if d == "Nat":
        text = text.replace(" (zero included)", "")
        context.append("Natural numbers include zero.")
        edits.append("domain convention")
    if body[0] == "or":
        context.append("Or includes the case where both conditions hold.")
        edits.append("inclusive or")
    return dict(record_id=row["record_id"], split=row["split"], refined_english=text,
                context=" ".join(context), change=", ".join(edits) or "unchanged")


def logic_cases():
    """Open-predicate probes distinguish readings even if existence is true for each."""
    cases = []
    for d in ("Nat", "Pos", "Int", "Rat", "Real"):
        for variant, a, b, phrase in [
            ("gap", ["<","x",2], [">","x",4], "x is below 2 or above 4"),
            ("overlap", [">","x",1], ["<","x",4], "x exceeds 1 or is below 4")]:
            both = ["and", a, b]
            either = ["or", a, b]
            options = [("inclusive", either, phrase)]
            if variant == "overlap":
                options += [("exclusive", ["and", either, ["not", both]], phrase + ", but not both"),
                            ("conjunction", both, "x exceeds 1 and is below 4")]
            for kind, expr, words in options:
                t = validate(["some", "x", d, expr])
                require(readback(render(t, True)) == lower(t), "Connective drift")
                probes = [v for v in (1, 2, 3, 4, 5) if evaluate(expr, v)]
                rejected = [v for v in (1, 2, 3, 4, 5) if not evaluate(expr, v)]
                noun = DOMAINS[d]
                article = "an" if d == "Int" else "a"
                cases.append(dict(case_id=f"{d}-{variant}-{kind}", domain=d,
                                  english=f"There exists {article} {noun} x such that {words}.",
                                  connective=kind, structured_ast=encode(t), mathematics=render(t),
                                  lean=render(t, True), accepted_probe=" ".join(map(str, probes)),
                                  rejected_probe=" ".join(map(str, rejected)) or "none among probes",
                                  split="diagnostic", verification_status="structural and integer probes"))
    return cases


def sample(rows, prior, seed=SEED):
    """Cover every observed stratum, with two of each outer quantifier per template."""
    rng = random.Random(seed)
    prior_trees = {r["structured_ast"] for r in prior}
    pool = defaultdict(list)
    for r in rows:
        if r["structured_ast"] not in prior_trees:
            pool[r["split"], r["difficulty"], r["mathematical_domain"]].append(r)
    slots = [(k, "all" if k[0] == "training" else "some", None) for k in sorted(pool)]
    # Purposefully include each review concern before filling the general strata.
    focus = [(("training","3","Pos"), "all", ["if", [">","x",0]]),
             (("training","3","Nat"), "all", ["if", ["≥","x",0]]),
             (("validation","3","Pos"), "some", ["or"]),
             (("training","1","Int"), "some", None)]
    templates = {q: list(range(8))*2 for q in ("all", "some")}
    for ids in templates.values():
        rng.shuffle(ids)
    selected, used, families = [], set(), Counter()
    rng.shuffle(slots)
    for group, q, prefix in focus + slots:
        i = templates[q].pop()
        eligible = [r for r in pool[group] if r["template_id"].endswith(f"-{i}")
                    and r["structured_ast"] not in used and json.loads(r["structured_ast"])[0] == q]
        if prefix:
            eligible = [r for r in eligible if json.loads(r["structured_ast"])[3][:len(prefix)] == prefix]
        rng.shuffle(eligible)
        row = min(eligible, key=lambda r: families[r["theorem_family_id"]])
        selected.append(row)
        used.add(row["structured_ast"])
        families[row["theorem_family_id"]] += 1
    rng.shuffle(selected)
    return selected


def build(folder: Path, seed=SEED):
    require(hashes() == json.loads(LOCK.read_text()), "Frozen source drift")
    rows = read(DATA/"synthetic_mathematics.csv", "synthetic_mathematics")
    prior = read(DATA/"reference/review_sample.csv", "synthetic_mathematics")
    log = json.loads((ROOT/"experiments/phase1_5/compilation.json").read_text())
    notes, alternatives = {}, {}
    for row in rows:
        key = row["record_id"].split("-")[0]
        tree = validate(json.loads(row["structured_ast"]))
        if key not in notes:
            notes[key] = assessment(key, tree)
        alternatives[row["record_id"]] = wording(row, tree)
    sample_rows = []
    for n, row in enumerate(sample(rows, prior, seed), 1):
        rid = row["record_id"]
        key, i = rid.split("-")
        source = {**row, **alternatives[rid], **notes[key]}
        item = {field: source.get(field, "") for field in SCHEMAS["review2"].split()}
        item.update(review_number=n, template_index=i, original_english=row["english_statement"],
                    lean_status="elaborated" if key.lower() in log["passed"] else "not checked")
        sample_rows.append(item)
    folder.mkdir(parents=True, exist_ok=False)
    write(folder/"wording.csv", "wording", list(alternatives.values()))
    write(folder/"mathematical_notes.csv", "assessment", list(notes.values()))
    write(folder/"connective_cases.csv", "logic_cases", logic_cases())
    write(folder/"review_sample_2.csv", "review2", sample_rows)
    template = Path(__file__).with_name("review_template.html").read_text(encoding="utf-8")
    payload = json.dumps(sample_rows, ensure_ascii=False).replace("<", "\\u003c")
    (folder/"review.html").write_text(template.replace("__SAMPLE__", payload),
                                     encoding="utf-8", newline="\n")
    files = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(folder.iterdir())}
    (folder/"manifest.json").write_text(json.dumps(dict(seed=seed, files=files), indent=2), encoding="utf-8")
    print(Counter(r["truth_assessment"] for r in notes.values()))
    print(Counter(r["change"] for r in alternatives.values()))
    print(Counter(r["redundancy"] for r in notes.values()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--seed", type=int, default=SEED)
    args = parser.parse_args()
    build(args.folder, args.seed)
