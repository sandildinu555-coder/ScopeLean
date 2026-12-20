"""Check data contracts and cross-table consistency without executing dataset text."""
import argparse
import json
import re
import unicodedata
from pathlib import Path

from scripts.datasets import DATA, ROOT, LEGACY, SCHEMAS, read
from scripts.import_mathdb import COMMIT
from scripts.import_mathdb import extract as mathdb_rows
from scripts.import_olympiad import extract as olympiad_rows
from scripts.migrate_dataset import restore
from scripts.pinned import HASHES


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def normalize(value: str) -> str:
    return " ".join(unicodedata.normalize("NFC", value).casefold().split())


def validate(folder: Path = DATA) -> dict[str, int]:
    tables = {name: read(folder / f"{name}.csv", name) for name in LEGACY}
    sources = {r["source_id"]: r for r in tables["sources"]}
    families = {}
    texts = set()
    for name, rows in tables.items():
        require(bool(rows), f"Empty table {name}")
        first = SCHEMAS[name].split()[0]
        ids = set()
        for row in rows:
            key = row[first]
            require(bool(key.strip()) and key not in ids, f"{name}: missing or duplicate {key}")
            ids.add(key)
            require(row["source_id"] in sources, f"{key}: unknown source")
            if "split" in row:
                expected = "diagnostic" if name == "semantic_errors" and key.startswith("M") else "development"
                require(row["split"] == expected, f"{key}: unexpected split")
            if "theorem_family_id" in row:
                family = row["theorem_family_id"]
                require(bool(family) and families.setdefault(family, row["split"]) == row["split"],
                        f"{key}: family leakage")
            for field in ("input", "english_statement", "english_problem", "original_statement"):
                if field in row:
                    text = normalize(row[field])
                    require(bool(text) and text not in texts, f"{key}: empty or duplicate problem")
                    texts.add(text)

    for source in sources.values():
        if source["source_type"] == "repository" and source["local_path"]:
            require(bool(re.fullmatch("[0-9a-f]{40}", source["repository_commit"])), "Missing pin")
        require(bool(source["license"] and source["usage"] and source["access_date"]), "Incomplete source")
    require(restore(folder) == json.loads((ROOT / "dataset.json").read_text(encoding="utf-8")),
            "Pilot round trip differs")
    senses = set()
    for row in tables["vocabulary"]:
        phrase = normalize(row["english_phrase"])
        sense = phrase, row["mathematical_symbol"], row["required_context"]
        require(all(row.values()) and phrase == row["normalized_phrase"], f"Invalid phrase {phrase}")
        require(sense not in senses, f"Duplicate sense {phrase}")
        senses.add(sense)
    for row in tables["pilot_phrases"]:
        require(any(s[:2] == (row["english_phrase"], row["mathematical_symbol"]) for s in senses),
                "Missing pilot vocabulary")
        require(row["count_source_id"] == ("archive" if row["count"] else ""), "Invalid count source")

    pilot = {r["key"]: r["number"] for r in tables["pilot"] if r["key"]}
    refs = tables["mathdb_evaluation"]
    require({r["target_id"]: r["mathdb_id"] for r in refs} == pilot, "Missing pilot target")
    for row in refs:
        key, number = row["target_id"], row["mathdb_id"]
        require(row["reference_commit"] == sources["mathdb"]["repository_commit"] == COMMIT
                and row["source_id"] == "mathdb" and bool(row["reference_lean"])
                and row["reference_file_path"] == f"problems/formal-conjectures/{number}/{key}.lean"
                and row["theorem_family_id"] == f"md-{number}"
                and row["source_sha256"] == HASHES.get(key + ".lean"), f"Bad target {key}")
    for row in tables["olympiad"]:
        year, number = int(row["year"]), int(row["problem_number"])
        name = f"Imo{year}Q{number}.lean"
        require(2017 <= year <= 2026 and 1 <= number <= 6 and row["competition"] == "IMO"
                and row["problem_id"] == row["theorem_family_id"] == f"IMO-{year}-{number}"
                and row["source_locator"] == "Archive/Imo/" + name and row["source_id"] == "archive"
                and row["source_sha256"] == HASHES.get(name) and bool(row["lean_statement"]),
                f"Bad Olympiad entry {name}")
    for row in tables["semantic_errors"]:
        require(all(row.values()) and row["correct_representation"] != row["incorrect_representation"]
                and row["correct_lean"] != row["incorrect_lean"], f"Bad pair {row['error_id']}")

    lean = (folder / "reference/Elementary.lean").read_text(encoding="utf-8").splitlines()
    for row in tables["basic_mathematics"]:
        key, proof = row["record_id"], row["lean_proof"]
        require(f"def {key} : Prop := {row['lean_statement']}" in lean
                and row["statement_verified"] == "true", f"Statement drift {key}")
        if proof:
            require(row["proof_verified"] == row["truth"] == "true"
                    and f"theorem proof_{key} : {key} := {proof}" in lean, f"Proof drift {key}")
        else:
            require(row["proof_verified"] == row["truth"] == "false"
                    and any(line.startswith(f"theorem refute_{key} : ¬ {key} :=") for line in lean),
                    f"Invalid negative control {key}")
    return {name: len(rows) for name, rows in tables.items()}


def compare_import(name: str, rows: list[dict]) -> None:
    expected = [{k: str(v) for k, v in row.items()} for row in rows]
    require(read(DATA / f"{name}.csv", name) == expected, f"{name}: differs from pinned import")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mathdb", type=Path, help="local MathDB repository root")
    parser.add_argument("--imo", type=Path, help="local Archive/Imo directory")
    args = parser.parse_args()
    counts = validate()
    if args.mathdb:
        compare_import("mathdb_evaluation", mathdb_rows(args.mathdb))
    if args.imo:
        compare_import("olympiad", olympiad_rows(args.imo))
    print(json.dumps(counts, indent=2))
