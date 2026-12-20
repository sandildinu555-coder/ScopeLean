"""Generate typed statements first, then realize them with controlled English."""
import argparse
import hashlib
import random
from collections import defaultdict
from pathlib import Path

from scripts.create_splits import export, partition
from scripts.datasets import write
from scripts.math_structure import (BIND, DOMAINS, LOGIC, OPS, REL, canonical, encode,
                                    latex, nodes, render, validate)

NUMERIC = ("Nat", "Pos", "Int", "Rat", "Real")
ALL = ("for every", "given any", "for each", "given a freely chosen", "for any",
       "given an arbitrary", "for an arbitrary", "for every choice of a")
SOME = ("there exists a", "there is a", "we can find a", "there is some",
        "one can choose a", "there is at least one", "there exists some", "we may select a")
WORDS = dict(zip(REL, ["equals", "differs from", "is less than", "is greater than",
                       "is at most", "is at least"]))


def english(t, i):
    if not isinstance(t, list):
        return str(t)
    op = t[0]
    if op in BIND:
        _, x, d, body = t
        intro = ALL[i] if op == "all" else SOME[i]
        if d in ("Int", "Seq", "Func") and intro.endswith(" a"):
            intro += "n"
        join = ", " if op == "all" else " such that "
        subject = f"integer sequence {x} indexed from zero" if d == "Seq" else f"{DOMAINS[d]} {x}"
        return intro + " " + subject + join + english(body, (i+3) % 8)
    a, b = english(t[1], i), english(t[2], i)
    if op == "if":
        return f"if {a}, then {b}" if i % 2 else f"{b} whenever {a}"
    if op in ("and", "or"):
        return f"({a}) {op} ({b})"
    if op == "apply":
        return f"{a}({b})"
    if op in REL:
        return f"{a} {WORDS[op] if i % 2 else op} {b}"
    if op == "^":
        return f"the square of {a}" if i % 2 else f"{a}²"
    return f"({a} {op} {b})"


def candidates(d):
    x, y = "x", "y"
    if d in {"Seq", "Func"}:
        f, arg = ("a", "Nat") if d == "Seq" else ("f", "Int")
        for rel in REL:
            yield ["all", f, d, ["some", x, arg, [rel, ["apply", f, x], 1]]]
        return
    for q in ("all", "some"):
        for op, lhs, rhs in zip(REL, [x, ["+", x, 1], x, ["*", 2, x], ["^", x, 2], x],
                                [2, 3, 4, 5, 9, 1]):
            yield [q, x, d, [op, lhs, rhs]]
        for op in (">", "<", "=", "≤", "≥"):
            other = "some" if q == "all" else "all"
            yield [q, x, d, [other, y, d, [op, y, x]]]
    for guard in ("≠", ">", "≥", "<"):
        for op, expr in [(">", ["^", x, 2]), ("≠", ["+", x, 1])]:
            yield ["all", x, d, ["if", [guard, x, 0 if guard != "<" else 3], [op, expr, 0]]]
    for logic in ("and", "or"):
        yield ["some", x, d, [logic, [">", x, 1], ["<", x, 4]]]


def difficulty(t):
    if t[2] in {"Seq", "Func"}:
        return 5
    ops = [n[0] for n in nodes(t)]
    depth = sum(o in BIND for o in ops)
    guarded = "if" in ops or t[2] == "Pos"
    if depth > 1:
        return 4 if guarded else 2
    return 3 if guarded or set(ops) & {"and", "or"} else 1


def uid(t):
    return hashlib.sha256(encode(t).encode()).hexdigest()[:16]


def generate(count=160, paraphrases=8, depth=2, domains=NUMERIC, operators=OPS, seed=151):
    if not (1 <= paraphrases <= 8 and depth in (1, 2) and count > 0
            and set(domains) <= set(DOMAINS) and set(operators) <= OPS):
        raise ValueError("Unsupported generation settings")
    rng = random.Random(seed)
    pool = {}
    for d in domains:
        for t in candidates(d):
            ops = [n[0] for n in nodes(t)]
            implied = {">", "if" if t[0] == "all" else "and"} if d == "Pos" else set()
            if d == "Pos" and len([o for o in ops if o in BIND]) > 1:
                implied |= {"if", "and"}
            if (set(ops) | implied) <= set(operators) and sum(o in BIND for o in ops) <= depth:
                pool[uid(canonical(t))] = validate(t)
    if len(pool) < count:
        raise ValueError(f"Requested {count} but only {len(pool)} distinct structures available")
    rows = []
    for key in rng.sample(sorted(pool), count):
        t = pool[key]
        binders = [n for n in nodes(t) if n[0] in BIND]
        family = canonical(t)
        cursor = family
        for _ in binders:
            cursor[1] = "D"
            cursor = cursor[2]
        split = partition(t)
        for i in rng.sample(range(8), paraphrases):
            text = english(t, i)
            rows.append(dict(record_id=f"S{key}-{i}", theorem_family_id=uid(family),
                             template_id=f"{uid(family)}-{i}", english_statement=text[0].upper()+text[1:]+".",
                             mathematical_statement=render(t), latex_statement=latex(t), structured_ast=encode(t),
                             lean_statement=render(t, True), mathematical_domain=t[2],
                             logical_operators=" ".join(n[0] for n in nodes(t) if n[0] in BIND or n[0] in LOGIC),
                             quantifier_depth=len(binders), variable_count=len(binders), difficulty=difficulty(t),
                             generation_method="prefix-v1", source_type="synthetic",
                             verification_status="structurally_validated", split=split))
    return rows


def save(folder, rows):
    write(folder / "synthetic_mathematics.csv", "synthetic_mathematics", rows)
    export(folder, rows)
    strata = defaultdict(list)
    for row in rows:
        strata[row["split"], row["difficulty"], row["mathematical_domain"]].append(row)
    sample = [sorted(group, key=lambda r: r["record_id"])[0] for group in strata.values()]
    write(folder / "reference/review_sample.csv", "synthetic_mathematics", sample)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("--count", type=int, default=160)
    p.add_argument("--paraphrases", type=int, default=8)
    p.add_argument("--depth", type=int, default=2)
    p.add_argument("--domains", nargs="+", default=NUMERIC)
    p.add_argument("--operators", nargs="+", default=sorted(OPS))
    p.add_argument("--seed", type=int, default=151)
    args = vars(p.parse_args())
    save(args.pop("folder"), generate(**args))
