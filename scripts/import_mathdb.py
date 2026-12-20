"""Extract the pilot's nine Target bodies from a local pinned MathDB tree."""
import argparse
import json
import re
from pathlib import Path

from scripts.datasets import ROOT, write
from scripts.pinned import pinned

COMMIT = "924bd70ab97fcf6f1eda41dac7ee1be7e0bc8bda"


def extract(root: Path) -> list[dict]:
    rows = []
    pilot = json.loads((ROOT / "dataset.json").read_text(encoding="utf-8"))
    for item in pilot["records"]:
        if item["group"] != "controlled":
            continue
        key, number = item["key"], item["number"]
        if not re.fullmatch(r"O\d+_conjecture\w*", key) or not isinstance(number, int):
            raise ValueError("Invalid pilot locator")
        path = Path("problems/formal-conjectures") / str(number) / (key + ".lean")
        text, digest = pinned(root / path)
        body = text.split("abbrev Target", 1)[1].split(" : Prop :=", 1)[1].split("end Problem")[0]
        rows.append(dict(target_id=key, mathdb_id=number, theorem_family_id=f"md-{number}",
                         reference_lean=body.strip(), reference_file_path=path.as_posix(),
                         reference_commit=COMMIT, reference_type="target_body_with_verdict" if "↔" in body else "target_body",
                         source_id="mathdb", source_sha256=digest, split="development"))
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    write(args.output, "mathdb_evaluation", extract(args.checkout))
