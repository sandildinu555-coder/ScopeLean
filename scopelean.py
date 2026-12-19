"""ScopeLean | offline pilot. Python 3.10+. No network or third-party Python packages."""

from pathlib import Path
import argparse, json, re, subprocess, tempfile
from collections import Counter
from dataclasses import dataclass
from difflib import SequenceMatcher

# Counts of phrase occurrences in 12 mathlib Archive/Imo files (2017–26 window).
# Labels are hand assigned. A nearest-example model suggests spelling repairs only.
IMO = {
    "for all": 5,
    "for any": 3,
    "for each": 5,
    "for every": 2,
    "there are": 5,
    "there exist": 1,
    "there exists": 5,
}
LEX = {k: ("∀" if k.startswith("for ") else "∃") for k in IMO}
LEX.update(dict.fromkeys(["every", "each", "any", "given any", "for arbitrary"], "∀"))
LEX.update(dict.fromkeys(["some", "there is", "there is some", "for some"], "∃"))
DOM = {
    "natural number": "Nat",
    "natural": "Nat",
    "integer": "Int",
    "positive integer": "Int",
    "positive natural": "Nat",
    "positive natural number": "Nat",
}
REL = {
    "is at least": "≥",
    "is at most": "≤",
    "is greater than": ">",
    "is less than": "<",
    "is equal to": "=",
    "equals": "=",
    "is not equal to": "≠",
    "!=": "≠",
    ">=": "≥",
    "<=": "≤",
}
VAR = r"[a-zA-Z]"
TERM = rf"(?:[0-9]+|a\({VAR}\)|{VAR})"
OP = r"[≠=<>≤≥]"


def choices(d):
    return "|".join(map(re.escape, sorted(d, key=len, reverse=True)))


class Review(ValueError):
    pass


@dataclass
class Tree:
    nodes: list
    body: str
    codomain: str

    def render(self, lean=False):
        def fmt(s):
            if lean:
                return re.sub(r"a\(([a-zA-Z])\)", r"(a \1)", s)
            return s.replace("Nat", "ℕ").replace("Int", "ℤ")

        text = self.body
        for q, v, t, guard in reversed(self.nodes):
            if guard:
                text = guard + (" → " if q == "∀" else " ∧ ") + text
            text = f"{q} {v} : {t}, {text}"
        return fmt(text)

    def declaration(self, name="claim"):
        param = f" (a : Nat → {self.codomain})" if "a(" in self.body else ""
        return f"def {name}{param} : Prop := {self.render(True)}"


def suggest(lead):
    """Multinomial character bigram classifier. Never silently edits a binder."""
    from math import log

    def features(s):
        return [s[i : i + 2] for i in range(len(s) - 1)]

    tables = {label: Counter() for label in "∀∃"}
    for phrase, count in IMO.items():
        tables[LEX[phrase]].update(features(phrase) * count)
    vocab = len(set().union(*tables.values()))

    def score(label):
        c = tables[label]
        return sum(log((1 + c[f]) / (sum(c.values()) + vocab)) for f in features(lead))

    return max(tables, key=score)


def expand(s, codomain):
    """Use supplied sequence context. Unspecified starting indices remain unresolved."""
    q = s.lower()
    bound = re.fullmatch(
        r"is (?:the sequence |the score )?a\(n\) bounded (?:from )?(above|below)", q
    )
    if bound and "a(n)" in s and codomain == "Int":
        pred = "B <= a(n)" if bound[1] == "below" else "a(n) <= B"
        return "there exists an integer B, for every natural n, " + pred
    suffix = re.fullmatch(
        r"(?:is )?(a\(n\) *[≠=<>≤≥] *[0-9]+) for (?:all |every |each )?n( *[<>≤≥] *[0-9]+)?",
        q,
    )
    if suffix and "a(n)" in s and "N" not in s:
        return "for all natural n" + (suffix[2] or "") + ", " + suffix[1]
    if q in ("no term is zero", "no term is 0"):
        raise Review(
            "Does the sequence start at n = 0 or n = 1? State the lower bound."
        )
    if "fixed point" in q:
        raise Review(
            "Do you mean every fixed point belongs to the list, or also the converse?"
        )
    if "infinitely often" in q:
        raise Review("Which values must recur? Give a threshold and a later index.")
    if "positive integer" in q and "occur" in q:
        raise Review("Can the witness index be zero? Specify the index domain.")
    return s


def parse(s, codomain="Nat"):
    if codomain not in ("Nat", "Int") or len(s) > 500:
        raise Review("Check the sequence type or split this long statement.")
    s = re.sub(r"\s+", " ", s.strip()).rstrip(".?")
    s = re.sub("^(?:Prove that |Show that )", "", s, flags=re.I)
    if re.search(r"\b(?:distinct|different|unique|exactly one)\b", s, re.I):
        raise Review(
            "Is distinctness or uniqueness required? This constraint needs an extension."
        )
    if re.search(
        r"\b(?:some|an?) (?:integer|natural number) [^,]* for (?:all|every|each)",
        s,
        re.I,
    ):
        raise Review(
            "Is the witness fixed or may it depend on the other variable? Put binders first."
        )
    if re.search(r"\b(?:numbers?|values?) [a-z]\b", s, re.I) and not re.search(
        "natural number", s, re.I
    ):
        raise Review("Which domain applies? Specify natural number or integer.")
    s = expand(s, codomain)
    for phrase, op in REL.items():
        s = re.sub(re.escape(phrase), op, s, flags=re.I)
    s = re.sub(r"\s+such that\s+", ", ", s, flags=re.I)
    parts = [p.strip() for p in s.split(",")]
    nodes = []
    types = {}
    for part in parts[:-1]:
        m = re.fullmatch(
            rf"(?i:({choices(LEX)}) (?:an? )?({choices(DOM)})) ({VAR})(?: *({OP}) *(\d+))?",
            part,
        )
        if not m:
            lead = part.lower().split(" natural")[0].split(" integer")[0]
            best = max(
                LEX,
                key=lambda k: (SequenceMatcher(None, k, lead).ratio(), IMO.get(k, 0)),
            )
            if SequenceMatcher(None, best, lead).ratio() > 0.72:
                raise Review(
                    f'Check the binder. Did you mean "{best}" ({LEX[best]})? IMO model suggests {suggest(lead)}. Confirm the intended scope?'
                )
            raise Review("Specify a quantifier, domain and one variable per comma.")
        word, domain, v, op, num = m.groups()
        if v in types or v == "a":
            raise Review(
                "Use fresh variable names. The name a is reserved for a sequence."
            )
        q, t = LEX[word.lower()], DOM[domain.lower()]
        guard = ""
        if domain.lower().startswith("positive"):
            if op:
                raise Review("Please separate the positivity and additional bound.")
            guard = f"0 < {v}"
        elif op:
            guard = f"{num} < {v}" if op == ">" else f"{v} {op} {num}"
        types[v] = t
        nodes.append((q, v, t, guard))
    if not nodes:
        raise Review(
            "Which variables are quantified, in which order and over which domains?"
        )

    def typ(x):
        if x.isdigit():
            return None
        if x.startswith("a("):
            if types.get(x[2]) != "Nat":
                raise Review("Which natural number indexes a?")
            return codomain
        if x not in types:
            raise Review(f"What binds {x}?")
        return types[x]

    pieces = re.split(r" (and|or|implies) ", parts[-1])
    if len(set(pieces[1::2])) > 1 and pieces[1::2] != ["implies", "or"]:
        raise Review("Clarify grouping of the logical connectives.")
    if nodes[-1][3] and nodes[-1][0] == "∃" and ("or" in pieces or "implies" in pieces):
        raise Review("Clarify the scope of the existence condition.")
    for j in range(0, len(pieces), 2):
        m = re.fullmatch(rf"({TERM}) *({OP}) *({TERM})", pieces[j])
        if not m:
            raise Review("Unsupported predicate. Use a comparison such as a(n) ≤ 1.")
        l, op, r = m.groups()
        if len({typ(l), typ(r)} - {None}) > 1:
            raise Review("How should Nat and Int be coerced?")
        pieces[j] = f"{l} {op} {r}"
    body = " ".join({"and": "∧", "or": "∨", "implies": "→"}.get(p, p) for p in pieces)
    for v in types:
        if not re.search(rf"\b{v}\b", body):
            raise Review(f"Why is {v} unused?")
    return Tree(nodes, body, codomain)


def route(text, mode="selective", codomain="Nat", approved=False):
    row = {"input": text, "type": codomain}
    try:
        tree = parse(text, codomain)
    except Review as err:
        return dict(
            row, status="abstain" if mode == "auto" else "review", reason=str(err)
        )
    row["math"] = tree.render()
    if mode == "full" and not approved:
        return dict(
            row, status="review", reason="Confirm the formula, domain and binder order."
        )
    return dict(row, status="draft", lean=tree.declaration())


# Controlled paraphrases of target bodies. Sequence definitions are abstracted.
# Numbers refer to mathdb-lean/problems at the commit in README.
CASES = [
    (
        406197,
        "O76141_conjecture",
        "Nat",
        "For every natural number n, a(n) is at most 1",
    ),
    (406072, "O100800_conjecture", "Nat", "For all natural n != 0, a(n) != 0"),
    (
        406078,
        "O104320_conjecture",
        "Nat",
        "For each natural n > 15, a(n) is greater than 0",
    ),
    (
        406092,
        "O109671_conjecture_prove",
        "Nat",
        "For each positive natural m, there exists a positive natural n such that a(n) equals m",
    ),
    (
        406210,
        "O92243_conjecture1_prove",
        "Int",
        "There exists a natural n > 250000 such that a(n) > 0",
    ),
    (
        406210,
        "O92243_conjecture2_prove",
        "Int",
        "There is an integer B, for every natural n, B <= a(n)",
    ),
    (
        406210,
        "O92243_conjecture3_prove",
        "Int",
        "There exists an integer B, for each natural number n, a(n) <= B",
    ),
    (
        406212,
        "O96535_conjecture",
        "Nat",
        "For every natural k, for any natural N, there exists a natural i such that i > N and a(i) = k",
    ),
    (
        406106,
        "O113019_conjecture",
        "Nat",
        "For all natural n, a(n) = n implies n = 1 or n = 32",
    ),
]
# Uncontrolled short paraphrases based on source questions. Deliberately incomplete context.
SHORT = [
    "Is a(n) ≤ 1 for all n?",
    "No term is zero.",
    "a(n) > 0 for n > 15.",
    "Does every positive integer occur?",
    "Can a(n) be positive for some n above 250000?",
    "Is a(n) bounded below?",
    "Is a(n) bounded above?",
    "Every number occurs infinitely often.",
    "Are 1 and 32 the only fixed points?",
]
TRAPS = [
    "For every number x, x = x",
    "For all natural x, x > y",
    "For all natural x, there exists a natural x, x = x",
    "For all natural n, there exists a distinct integer x, x > n",
    "Some integer B works for all natural n, a(n) <= B",
    "For evry natural x, x = x",
]


def audit(root, imo=None):
    checks = []
    for i, (num, key, typ, s) in enumerate(CASES):
        file = root / "problems" / "formal-conjectures" / str(num) / (key + ".lean")
        ref = (
            file.read_text(encoding="utf8")
            .split(" : Prop :=")[-1]
            .split("end Problem")[0]
            .strip()
        )
        # Only use the fixed, trusted upstream snapshot. Normalize mathlib notation.
        if key.startswith("O113019"):
            ref = ref.split("↔")[1].strip()
        ref = (
            ref.replace("ℕ", "Nat")
            .replace("ℤ", "Int")
            .replace("∃ n > 250000,", "∃ n : Nat, n > 250000 ∧")
        )
        tree = parse(s, typ)
        checks.extend(
            [
                tree.declaration(f"candidate{i}"),
                f"def reference{i} (a : Nat → {typ}) : Prop := {ref}",
                f"example : candidate{i} = reference{i} := by rfl",
            ]
        )
    for i, (s, case) in enumerate(zip(SHORT, CASES)):
        try:
            tree = parse(s, case[2])
        except Review:
            continue
        checks.extend(
            [
                tree.declaration(f"short{i}"),
                f"example : short{i} = reference{i} := by rfl",
            ]
        )
    print("Short comparisons attempted", sum(x.startswith("def short") for x in checks))
    # Negative controls must be well typed but fail definitional equality.
    mutations = [
        (1, CASES[1][-1].replace(" != 0,", ",")),
        (2, CASES[2][-1].replace("> 15", ">= 15")),
        (6, "For each natural n, there exists an integer B, a(n) <= B"),
    ]

    def run(lines):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "Audit.lean"
            p.write_text("\n".join(lines), encoding="utf8")
            return subprocess.run(
                ["lean", str(p)], capture_output=True, text=True, timeout=60
            )

    for j, (i, s) in enumerate(mutations):
        checks.append(parse(s, CASES[i][2]).declaration("changed" + str(j)))
    r = run(checks)
    if r.returncode:
        raise RuntimeError(r.stdout + r.stderr)
    print(
        "Lean accepted", len(CASES), "reference comparisons and 3 changed declarations."
    )
    for j, (i, _) in enumerate(mutations):
        r = run(checks + [f"example : changed{j} = reference{i} := by rfl"])
        if not r.returncode or "rfl" not in r.stdout:
            raise RuntimeError(r.stdout)
    print("All 3 changes failed rfl as expected.")
    if imo:
        files = sorted(
            p for p in imo.glob("Imo20??Q*.lean") if 2017 <= int(p.name[3:7]) <= 2026
        )
        counts = Counter(
            w
            for p in files
            for w in re.findall(choices(IMO), p.read_text(encoding="utf8").lower())
        )
        print("IMO files", len(files), "phrase counts", counts)
        if counts != IMO:
            raise ValueError("Corpus changed. Check revision.")


def pilot():
    groups = {
        "controlled": [(s, t) for _, _, t, s in CASES],
        "short": [(s, c[2]) for s, c in zip(SHORT, CASES)],
        "stress": [(s, "Nat") for s in TRAPS],
    }
    for label, items in groups.items():
        for mode in ["auto", "selective", "full"]:
            rows = [route(s, mode, t) for s, t in items]
            print(label, mode, dict(Counter(r["status"] for r in rows)))
    assert all(route(s)["status"] == "review" for s in TRAPS)
    assert all(route(s, "auto", t)["status"] == "draft" for _, _, t, s in CASES)
    assert "lean" not in route(CASES[0][-1], "full")
    assert "lean" in route(CASES[0][-1], "full", approved=True)
    assert (
        parse("For all natural x, there exists a natural y, x < y").render()
        != parse("There exists a natural y, for all natural x, x < y").render()
    )
    assert route("For all natural x, x = x; #eval 1")["status"] == "review"
    assert route("For all natural x, x >= 2")["status"] == "draft"


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("text", nargs="*")
    p.add_argument("--mode", choices=["full", "auto", "selective"], default="selective")
    p.add_argument(
        "--seq", choices=["Nat", "Int"], default="Nat", help="codomain of sequence a"
    )
    p.add_argument("--batch", type=Path, help="one input per line")
    p.add_argument(
        "--queue", type=Path, help="new JSON file for reviews, never overwritten"
    )
    p.add_argument("--resume", type=Path, help="interactively review a previous queue")
    p.add_argument("--pilot", action="store_true")
    p.add_argument(
        "--audit", type=Path, help="trusted local mathdb-lean/problems checkout"
    )
    p.add_argument("--imo", type=Path)
    p.add_argument(
        "--dataset", action="store_true", help="export annotated pilot as JSON"
    )
    args = p.parse_args()
    if args.dataset:
        records = []
        for (number, key, typ, s), short in zip(CASES, SHORT):
            for group, text in [("controlled", s), ("short", short)]:
                records.append(
                    dict(
                        number=number, key=key, group=group, **route(text, codomain=typ)
                    )
                )
        records.extend(dict(group="stress", **route(s)) for s in TRAPS)
        print(
            json.dumps(
                dict(phrases=LEX, counts=IMO, records=records),
                ensure_ascii=False,
                indent=2,
            )
        )
        return
    if args.pilot:
        pilot()
    if args.audit:
        audit(args.audit, args.imo)
    todo = [(s, args.seq) for s in args.text]
    if args.batch:
        todo.extend(
            (s, args.seq)
            for s in args.batch.read_text(encoding="utf8").splitlines()
            if s.strip()
        )
    if args.resume:
        todo.extend(
            (r["input"], r["type"])
            for r in json.loads(args.resume.read_text(encoding="utf8"))
        )
    pending = []
    for s, t in todo:
        mode = "full" if args.resume else args.mode
        row = route(s, mode, t)
        if mode == "full":
            while True:
                print(s, "\n", row.get("math", ""), row["reason"])
                ans = input(
                    "Enter to defer, y to approve a displayed formula, or type revised English > "
                ).strip()
                if not ans:
                    break
                if ans == "y":
                    if "math" not in row:
                        continue
                    row = route(s, mode, t, True)
                    break
                s = ans
                row = route(s, mode, t)
        print(json.dumps(row, ensure_ascii=False))
        if row["status"] == "review":
            pending.append(row)
    if args.queue:
        with args.queue.open("x", encoding="utf8") as f:
            json.dump(pending, f, ensure_ascii=False, indent=2)
    if not (todo or args.audit or args.pilot):
        p.print_help()


if __name__ == "__main__":
    main()
