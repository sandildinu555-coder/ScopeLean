"""Assign whole domain-independent families, with a reserved quantifier prefix."""
import json
from pathlib import Path
import argparse
from scripts.datasets import write
from scripts.math_structure import DOMAINS


def reserved(t):
    return t[0] == "some" and t[3][0] == "all"


def partition(t):
    if reserved(t):
        return "testing"
    if t[0] == "some" and (t[3][0] in {"and", "or"} or isinstance(t[3][1], list)):
        return "validation"
    return "training"


def export(folder, rows):
    for split in ("training", "validation", "testing"):
        subset = [r for r in rows if r["split"] == split]
        if subset:
            write(folder / split / "inputs.csv", "inputs",
                  [{k: r[k] for k in ("record_id", "english_statement")} for r in subset])
    extra = {}
    comparisons = {">": "exceeds", "<": "is strictly below", "=": "coincides with",
                   "≥": "is no smaller than", "≤": "does not exceed"}
    for r in rows:
        if r["split"] != "testing":
            continue
        tree = json.loads(r["structured_ast"])
        key = r["record_id"].split("-")[0]
        domain = DOMAINS[tree[2]]
        verb = comparisons[tree[3][3][0]]
        extra[key] = (f"A single {domain} x can be fixed so that each {domain} y {verb} x."
                      if tree[2] != "Int" else f"An integer x can be fixed so that each integer y {verb} x.")
    if extra:
        write(folder / "testing/paraphrases.csv", "inputs",
              [dict(record_id=k, english_statement=v) for k, v in extra.items()])


def bundle(destination: Path):
    """Export labels exclusively for training and plain shuffled lines for inference."""
    import hashlib
    import random
    from scripts.datasets import DATA, read

    lock = json.loads((DATA / "reference/phase1_5.lock.json").read_text())
    for name, digest in lock.items():
        if hashlib.sha256((DATA / name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"Frozen data changed: {name}")
    destination.mkdir(parents=True, exist_ok=False)
    rows = read(DATA / "synthetic_mathematics.csv", "synthetic_mathematics")
    write(destination / "fit/train.csv", "synthetic_mathematics",
          [r for r in rows if r["split"] == "training"])
    for name in ("validation/inputs", "testing/inputs", "testing/paraphrases"):
        inputs = read(DATA / (name + ".csv"), "inputs")
        random.Random(151).shuffle(inputs)
        path = destination / "infer" / (name.replace("/", "_") + ".json")
        path.parent.mkdir(exist_ok=True)
        path.write_text(json.dumps([r["english_statement"] for r in inputs],
                                   ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Export a fresh model-facing bundle")
    parser.add_argument("destination", type=Path)
    bundle(parser.parse_args().destination)
