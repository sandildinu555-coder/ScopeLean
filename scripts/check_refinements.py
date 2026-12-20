"""Compile new core declarations and prove guard simplifications from trusted generator output."""
from pathlib import Path
import subprocess
import tempfile

from scripts.generate_mathematics import candidates
from scripts.math_structure import render
from scripts.refine_review import simplify, logic_cases


def checks():
    for d in ("Nat", "Pos"):
        for i, t in enumerate(candidates(d)):
            _, smaller = simplify(t)
            if not smaller:
                continue
            yield f"theorem guard{d}{i} : {render(t, True)} ↔ {render(smaller, True)} := by\n" + (
                "  constructor\n  · intro h x hx\n    exact h x hx (by omega)\n"
                "  · intro h x hx _\n    exact h x hx" if d == "Pos" else
                "  constructor\n  · intro h x\n    exact h x (Nat.zero_le x)\n"
                "  · intro h x _\n    exact h x")
    for i, row in enumerate(logic_cases()):
        if row["domain"] in {"Int", "Nat", "Pos"}:
            yield f"def connective{i} : Prop := {row['lean']}"


def check():
    lines = list(checks())
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "Refinements.lean"
        path.write_text("\n\n".join(lines), encoding="utf-8")
        proc = subprocess.run(["lean", "-j1", "-DmaxHeartbeats=200000", path.name],
                              cwd=tmp, capture_output=True, encoding="utf-8", timeout=60)
        if proc.returncode or proc.stderr or proc.stdout:
            raise ValueError(proc.stdout + proc.stderr)
    return sum(line.startswith("theorem") for line in lines), sum(line.startswith("def") for line in lines)


if __name__ == "__main__":
    print("Guard equivalences and connective declarations", check())
