"""Fail closed on identity overlap. Report lexical similarity separately."""
import argparse
from collections import Counter
import hashlib
import itertools
import json
import re

from scripts.create_splits import partition, reserved
from scripts.datasets import DATA, read
from scripts.freeze_mathdb import COMMIT
from scripts.math_structure import canonical, encode
from scripts.validate import normalize, require

LOCK = DATA / "reference/phase1_5.lock.json"
FILES = ["synthetic_mathematics.csv", "mutations.csv", "reference/mathdb_holdout.csv",
         "clarifications.csv", "reference/review_sample.csv", "testing/paraphrases.csv",
         "training/inputs.csv", "validation/inputs.csv", "testing/inputs.csv"]


def hashes():
    return {f: hashlib.sha256((DATA / f).read_bytes()).hexdigest() for f in FILES}


def source_aliases(row):
    """Map repository-specific file paths to common upstream identities."""
    path = row.get("source_locator", "")
    aliases = set()
    for pattern, label in [(r"ErdosProblems/(\d+)\.", "erdos"),
                           (r"Imo(\d{4})Q(\d)", "imo"), (r"OEIS/O?(\d+)", "oeis")]:
        match = re.search(pattern, path, re.I)
        if match:
            aliases.add((label, *match.groups()))
    if row.get("mathdb_id"):
        aliases.add(("md", row["mathdb_id"]))
    if row.get("target_id", "").startswith("O"):
        aliases.add(("oeis", row["target_id"].split("_")[0][1:]))
    if row.get("competition") == "IMO":
        aliases.add(("imo", row["year"], row["problem_number"]))
    return aliases


def external_check(external, development):
    seen = set().union(*(source_aliases(r) for r in development))
    targets = {normalize(r["reference_lean"]) for r in development if "reference_lean" in r}
    identities = set()
    for r in external:
        keys = source_aliases(r)
        require(("erdos", r["target_id"][1:]) in keys and keys.isdisjoint(seen), "Source overlap")
        seen.update(keys)
        require(r["reference_commit"] == COMMIT and r["source_sha256"].startswith(r["target_hash"])
                and r["split"] == "external", "Bad provenance")
        for field in ("question_id", "statement_id", "target_hash", "theorem_family_id"):
            value = field, r[field]
            require(value not in identities, "Repeated reference")
            identities.add(value)
        text = normalize(r["reference_lean"].split(":=", 1)[-1])
        require(text not in targets, "Repeated target body")
        targets.add(text)


def isolation(rows, pairs):
    groups, seen, parents = {}, set(), {}
    for row in rows:
        t = json.loads(row["structured_ast"])
        split = row["split"]
        require(split == partition(t) and (split == "testing") == reserved(t), "Reserved split violation")
        for field in ("record_id", "english_statement"):
            value = field, normalize(row[field])
            require(value not in seen, "Duplicate input")
            seen.add(value)
        for k, v in [("ast", encode(canonical(t))), ("family", row["theorem_family_id"]),
                     ("template", row["template_id"]), ("lean", row["lean_statement"])]:
            require(groups.setdefault((k, v), split) == split, "Cross-split identity")
    for r in pairs:
        require(r["split"] == "diagnostic" and parents.setdefault(r["parent_id"], r["original_ast"])
                == r["original_ast"], "Inconsistent mutation parent")
        for side in ("original_ast", "mutated_ast"):
            require(("ast", encode(canonical(json.loads(r[side])))) not in groups, "Mutation leakage")
    return len(parents)


def near_duplicates(rows):
    """Token-bigram Jaccard. Do not strip comparison symbols or numerals."""
    features = []
    for r in rows:
        tokens = re.findall(r"\w+|[^\s\w]", normalize(r["english_statement"]))
        features.append((r, set(zip(tokens, tokens[1:]))))
    hits = []
    for (a, x), (b, y) in itertools.combinations(features, 2):
        if a["split"] == b["split"]:
            continue
        score = len(x & y) / len(x | y)
        if score >= .8:
            hits.append([a["record_id"], b["record_id"], round(score, 3)])
    return hits


def audit():
    def table(name):
        return read(DATA / f"{name}.csv", name)
    rows, pairs = table("synthetic_mathematics"), table("mutations")
    parents = isolation(rows, pairs)
    external = read(DATA / "reference/mathdb_holdout.csv", "external")
    require(len(external) == 30, "Missing external targets")
    external_check(external, table("mathdb_evaluation") + table("olympiad"))
    for split in ("training", "validation", "testing"):
        inputs = read(DATA / split / "inputs.csv", "inputs")
        require(inputs == [{k:r[k] for k in ("record_id", "english_statement")}
                           for r in rows if r["split"] == split], "Input export drift")
    extra = read(DATA / "testing/paraphrases.csv", "inputs")
    test_ids = {r["record_id"].split("-")[0] for r in rows if r["split"] == "testing"}
    require({r["record_id"] for r in extra} == test_ids and len(extra) == len(test_ids), "Missing prompt")
    development = []
    for name, field in [("basic_mathematics","english_statement"), ("pilot","input"),
                        ("olympiad","english_problem"), ("clarifications","original_statement")]:
        for i, r in enumerate(table(name)):
            development.append(dict(record_id=f"{name}-{i}", english_statement=r[field], split="other"))
    corpus = rows + [dict(r, split="testing") for r in extra] + development
    require(len({normalize(r["english_statement"]) for r in corpus}) == len(corpus), "Duplicate English")
    return dict(splits=Counter(r["split"] for r in rows),
                structures=len({r["structured_ast"] for r in rows}),
                families=len({r["theorem_family_id"] for r in rows}),
                held_out=sorted({r["theorem_family_id"] for r in rows if r["split"]=="testing"}),
                external=len(external), parents=parents, near_matches=near_duplicates(corpus))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--freeze", action="store_true")
    result = audit()
    current = hashes()
    if p.parse_args().freeze:
        with LOCK.open("x", encoding="utf-8") as out:
            json.dump(current, out, indent=2)
    require(current == json.loads(LOCK.read_text()), "Frozen release drift")
    print(json.dumps(result, indent=2))
