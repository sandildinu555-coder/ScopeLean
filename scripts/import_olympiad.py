"""Extract pinned mathlib theorem signatures or stage authorized IMO records locally."""
import argparse
import re
from pathlib import Path

from scripts.datasets import DATA, read, write
from scripts.pinned import pinned

# Synthetic summaries of the mathematical tasks, kept separate from Lean solutions.
SAMPLE = {
    (2019, 1): ("functional equations",
                "Classify integer self-maps satisfying the displayed identity for every integer pair.",
                "f : ℤ → ℤ, ∀ a b ∈ ℤ, f(2a) + 2f(b) = f(f(a+b))"),
    (2020, 2): ("inequalities",
                "Establish the strict bound below for four nonincreasing positive real weights of total mass one.",
                "a ≥ b ≥ c ≥ d > 0, a+b+c+d = 1 ⇒ (a+2b+3c+4d) aᵃ bᵇ cᶜ dᵈ < 1"),
    (2019, 2): ("geometry", "Show that the four constructed points lie on one circle under the stated triangle and angle conditions.",
                "See signature for incidence and angle hypotheses ⇒ Concyclic {P,Q,P₁,Q₁}"),
    (2019, 4): ("number theory", "Classify positive integer solutions of the factorial identity.",
                "k,n ≥ 1, k! = ∏_{0≤i<n} (2ⁿ − 2ⁱ)"),
    (2021, 1): ("combinatorics", "Find a same-color pair with square sum in any two-coloring of the indicated integer interval.",
                "n ≥ 100, c : [n,2n]∩ℤ → {0,1} ⇒ ∃ distinct i,j in interval, c(i)=c(j) ∧ IsSquare(i+j)"),
    (2024, 1): ("number theory", "Classify real slopes whose initial floor sums are divisible by the number of terms.",
                "α ∈ ℝ, ∀ n ∈ ℕ₊, n ∣ ∑_{k=1}^n ⌊kα⌋"),
    (2024, 2): ("number theory", "Classify positive integer pairs with an eventually constant gcd in the displayed sequence.",
                "a,b ∈ ℕ₊, ∃ g,N ∈ ℕ₊, ∀ n ≥ N, gcd(aⁿ+b,bⁿ+a)=g"),
    (2024, 3): ("sequences", "Prove eventual periodicity along at least one parity of a positive integer sequence with the given eventual frequency rule.",
                "Eventually aₙ = #{1 ≤ i < n : aᵢ = aₙ₋₁} ⇒ even or odd subsequence eventually periodic"),
    (2024, 5): ("games", "Minimize worst-case attempts in the hidden-monster grid game defined in the source.",
                "min {k : some strategy forces a win in ≤ k attempts on the 2024 × 2023 board}"),
    (2024, 6): ("functional equations", "Find the smallest uniform bound on the number of values of the symmetric sum.",
                "f : ℚ → ℚ, ∀ x,y, f(x+f(y))=f(x)+y ∨ f(f(x)+y)=x+f(y). Bound #{f(x)+f(−x) : x ∈ ℚ}"),
    (2025, 3): ("number theory", "Determine the optimal linear bound on all positive integer self-maps satisfying this divisibility condition.",
                "∀ a,b ≥ 1, f(a) ∣ bᵃ − f(b)^f(a) in ℤ. Minimize c with ∀ admissible f, ∀ n ≥ 1, f(n) ≤ cn"),
    (2026, 5): ("functional inequalities", "Classify positive real self-maps satisfying both bounds for all positive inputs.",
                "∀ x,y > 0, √((x²+f(y)²)/2) ≥ (f(x)+y)/2 ≥ √(x f(y))"),
}


def extract(folder: Path) -> list[dict]:
    rows = []
    for (year, number), (topic, english, math) in SAMPLE.items():
        name = f"Imo{year}Q{number}.lean"
        text, digest = pinned(folder / name)
        match = re.search(r"^(?:public )?theorem ((?:_root_\.)?(?:imo\d+_?q\d+|result)\b.*?) :=",
                          text[text.index("theorem imo2019_q2"):] if (year, number) == (2019, 2) else text,
                          re.MULTILINE | re.DOTALL)
        if not match:
            raise ValueError(f"No signature in {name}")
        header = match[1]
        key = f"IMO-{year}-{number}"
        rows.append(dict(problem_id=key, theorem_family_id=key, competition="IMO",
                         year=year, problem_number=number, english_problem=english,
                         mathematical_representation=math, lean_statement=header,
                         mathematical_topic=topic, source_id="archive", source_locator=f"Archive/Imo/{name}",
                         source_sha256=digest, license="Apache-2.0", annotation_method="AI summary + extracted signature",
                         verification_status="uncompiled", split="development"))
    return rows


def stage_local(path: Path, destination: Path) -> None:
    """Keep permission-limited, user-transcribed CSV data out of public tables."""
    if Path(destination.name).suffix != ".csv":
        raise ValueError("Expected CSV")
    rows = read(path, "olympiad")
    seen = set()
    for row in rows:
        key = int(row["year"]), int(row["problem_number"])
        if (row["competition"] != "IMO" or row["source_id"] != "imo" or
                not 2017 <= key[0] <= 2026 or not 1 <= key[1] <= 6 or key in seen or
                not all(row[k].strip() for k in ("source_locator", "license", "english_problem"))):
            raise ValueError(f"Invalid local IMO record {key}")
        seen.add(key)
        name = f"IMO-{key[0]}-{key[1]}"
        row.update(problem_id=name, theorem_family_id=name, split="quarantine",
                   verification_status="unreviewed")
    write(DATA / "raw" / destination.name, "olympiad", rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--authorized-local-csv", action="store_true")
    args = parser.parse_args()
    if args.authorized_local_csv:
        stage_local(args.source, args.output)
    else:
        write(args.output, "olympiad", extract(args.source))
