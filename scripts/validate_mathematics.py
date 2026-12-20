"""Rebuild fixtures before comparing CSVs. Compile only in-memory generator output."""
import argparse
from collections import Counter, deque
import json
import re
from pathlib import Path
import subprocess
import tempfile
import time

from scripts.datasets import DATA, read
from scripts.generate_mathematics import generate
from scripts.generate_mutations import generate as mutations
from scripts.math_structure import validate, render
from scripts.validate import require


def readback(text):
    """Parse the closed, fully parenthesized Lean subset back to prefix form.

    This checks binder positions and guard placement independently of formatting.
    It is not a general Lean parser or an English translation stage.
    """
    tokens = deque(re.findall(r"∃!|[A-Za-z]+|[0-9]+|[^\s]", text))

    def take():
        require(bool(tokens), "Incomplete expression")
        return tokens.popleft()

    def expect(token):
        require(take() == token, f"Expected {token}")

    def expression():
        token = take()
        if token != "(":
            require(token is not None and token.isalnum(), "Missing term")
            return int(token) if token.isdigit() else token
        head = take()
        if head in ("∀", "∃", "∃!"):
            name = take()
            expect(":")
            domain = take()
            if domain == "(":
                domain = {"Nat": "Seq", "Int": "Func"}[take()]
                for tok in ("→", "Int", ")"):
                    expect(tok)
            expect(",")
            value = [{"∀":"all","∃":"some","∃!":"unique"}[head], name, domain, expression()]
        elif head == "¬":
            value = ["not", expression()]
        else:
            # Put the first token back for nested arithmetic and comparisons.
            tokens.appendleft(head)
            left = expression()
            symbol = take()
            if symbol.isalnum() or symbol == "(":
                tokens.appendleft(symbol)
                value = ["apply", left, expression()]
            else:
                value = [{"∧":"and","∨":"or","→":"if"}.get(symbol, symbol), left, expression()]
        expect(")")
        return value

    result = expression()
    require(not tokens, "Unexpected trailing text")
    return validate(result)


def lower(t):
    if not isinstance(t, list):
        return t
    if t[0] in ("all", "some", "unique") and t[2] == "Pos":
        op, x, _, body = t
        return [op, x, "Nat", ["if" if op == "all" else "and", [">", x, 0], lower(body)]]
    return [lower(v) for v in t]


def verify(folder=DATA):
    rows = generate()
    pairs = mutations()
    for table, expected in [("synthetic_mathematics", rows), ("mutations", pairs)]:
        actual = read(folder / (table + ".csv"), table)
        require(actual == [{k: str(v) for k, v in r.items()} for r in expected],
                f"{table}: generator drift")
    for row in rows:
        t = validate(json.loads(row["structured_ast"]))
        require(render(t, True) == row["lean_statement"], "Lean drift")
        require(readback(row["lean_statement"]) == lower(t), "Binder or guard drift")
    for pair in pairs:
        for side in ("original", "mutated"):
            require(readback(pair[side+"_lean"]) == lower(json.loads(pair[side+"_ast"])),
                    "Mutation drift")
    return rows, pairs


def compile_core(rows, pairs):
    expressions = {"s"+r["record_id"][1:17]: r["lean_statement"] for r in rows}
    for i, pair in enumerate(pairs):
        for side in ("original", "mutated"):
            expressions[f"{side}{i}"] = pair[side+"_lean"]
    eligible = {key: expr for key, expr in expressions.items()
                if not any(word in expr for word in ("Real", "Rat", "∃!"))}
    report = {"lean": subprocess.check_output(["lean", "--version"], text=True, timeout=15).strip(),
              "selected": dict(Counter(key[0] for key in eligible)),
              "excluded": sorted(set(expressions) - set(eligible)), "passed": [], "failed": {}, "warnings": []}
    start = time.monotonic()
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "Generated.lean"

        def run(keys):
            lines = [f"def fixture_{k} : Prop := {eligible[k]}" for k in keys]
            path.write_text("\n".join(lines), encoding="utf-8")
            proc = subprocess.run(["lean", "-j1", "-DmaxHeartbeats=200000", path.name], cwd=tmp,
                                  timeout=60, encoding="utf-8", capture_output=True)
            if proc.returncode == 0:
                report["warnings"].extend((proc.stdout + proc.stderr).splitlines())
                report["passed"].extend(keys)
            elif len(keys) > 1:
                mid = len(keys)//2
                run(keys[:mid])
                run(keys[mid:])
            else:
                report["failed"][keys[0]] = proc.stdout + proc.stderr
        run(list(eligible))
    report["seconds"] = round(time.monotonic()-start, 3)
    return report


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--compile-log", type=Path)
    args = p.parse_args()
    rows, pairs = verify()
    print(Counter(r["split"] for r in rows), len(pairs))
    if args.compile_log:
        report = compile_core(rows, pairs)
        with args.compile_log.open("x", encoding="utf-8") as out:
            json.dump(report, out, indent=2)
        print(report["selected"], len(report["passed"]), len(report["failed"]), report["seconds"])
        require(not report["failed"], "Lean failures")
