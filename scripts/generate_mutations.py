"""One named edit per pair. These fixtures stay together in a diagnostic holdout."""
from pathlib import Path
import argparse

from scripts.datasets import write
from scripts.math_structure import encode, render, validate, canonical
from scripts.generate_mathematics import uid


def edits(k):
    x, y = "x", "y"

    def all_x(p, d="Int"):
        return ["all", x, d, p]

    def entails(a, b):
        return all_x(["if", a, b])

    p, q = [">", x, k], ["≠", x, k]
    r = ["=", y, ["+", x, k]]
    yield "order", all_x(["some", y, "Int", r]), ["some", y, "Int", all_x(r)], "Move the witness outside the universal."
    yield "quantifier", all_x(p), ["some", x, "Int", p], "Replace universal by existential."
    yield "assumption", entails(p, q), all_x(q), "Remove the lower bound premise."
    yield "reverse", entails(q, p), entails(p, q), "Exchange premise and conclusion."
    yield "domain", all_x(["≥", ["+", x, k], 0]), all_x(["≥", ["+", x, k], 0], "Nat"), "Restrict integers to naturals."
    yield "direction", all_x(p), all_x(["<", x, k]), "Reverse strict order."
    yield "boundary", all_x(p), all_x(["≥", x, k]), "Include the endpoint."
    times = ["≠", ["*", x, k], 0]
    yield "nonzero", entails(["≠", x, 0], times), all_x(times), "Remove the nonzero guard."
    positive = [">", ["*", x, k], 0]
    yield "positivity", entails([">", x, 0], positive), all_x(positive), "Drop strict positivity."
    yield "dependency", all_x(["some", y, "Int", r]), all_x(["some", y, "Int", ["=", y, ["+", y, k]]]), "Replace the outer variable with the witness."
    yield "negation", all_x(q), ["not", all_x(q)], "Negate the entire proposition."
    small = ["and", [">", x, 0], ["≤", x, k]]
    yield "uniqueness", ["unique", x, "Nat", small], ["some", x, "Nat", small], "Remove uniqueness."

    def sequence(start):
        return ["all", "a", "Seq", ["all", "n", "Nat",
                ["if", ["≥", "n", start], ["≠", ["apply", "a", "n"], k]]]]

    yield "index", sequence(1), sequence(0), "Include index zero."
    a = ["apply", "f", k]
    b = ["apply", "f", 0]
    pred = [">", a, 0]
    yield "conjunction", ["some", "f", "Func", ["and", pred, ["=", b, 0]]], ["some", "f", "Func", pred], "Drop the value at zero."
    yield "grouping", all_x(["=", ["*", ["+", x, 1], k], 0]), all_x(["=", ["+", x, ["*", 1, k]], 0]), "Move multiplication inside the sum."


def generate():
    rows = []
    for k in range(7, 15):
        for name, a, b, explanation in edits(k):
            validate(a)
            validate(b)
            if canonical(a) == canonical(b):
                raise ValueError("No structural change")
            evidence = ""
            if name == "uniqueness":
                evidence = f"1 and 2 are distinct positive naturals at most {k}. Existence holds and uniqueness fails."
            rows.append(dict(mutation_id=f"M{k}-{name}", parent_id="D"+uid(canonical(a)),
                             original_ast=encode(a), mutated_ast=encode(b),
                             original_mathematics=render(a), mutated_mathematics=render(b),
                             original_lean=render(a, True), mutated_lean=render(b, True),
                             mutation_type=name, expected_difference=explanation,
                             verification_method="explicit witnesses" if evidence else "typed AST comparison",
                             semantic_relationship="verified_inequivalent" if evidence else "structurally_different",
                             counterexample_if_available=evidence, split="diagnostic"))
    return rows


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    write(p.parse_args().folder / "mutations.csv", "mutations", generate())
