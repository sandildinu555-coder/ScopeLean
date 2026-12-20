"""Archive pilot records separately so draft outputs cannot become references."""
import argparse
import json
from pathlib import Path

from scripts.datasets import ROOT, SCHEMAS, read, write


def restore(folder: Path) -> dict:
    phrases = read(folder / "pilot_phrases.csv", "pilot_phrases")
    records = []
    for row in read(folder / "pilot.csv", "pilot"):
        item = {k: row[k] for k in SCHEMAS["pilot"].split()[1:10] if row[k]}
        if "number" in item:
            item["number"] = int(item["number"])
        records.append(item)
    return {
        "phrases": {r["english_phrase"]: r["mathematical_symbol"] for r in phrases},
        "counts": {r["english_phrase"]: int(r["count"]) for r in phrases if r["count"]},
        "records": records,
    }


def migrate(folder: Path) -> None:
    original = json.loads((ROOT / "dataset.json").read_text(encoding="utf-8"))
    phrases = []
    for phrase, symbol in original["phrases"].items():
        count = original["counts"].get(phrase, "")
        phrases.append(dict(english_phrase=phrase, mathematical_symbol=symbol,
                            count=count, source_id="pilot", count_source_id="archive" if count else ""))
    records = []
    for i, item in enumerate(original["records"], 1):
        row = dict.fromkeys(SCHEMAS["pilot"].split(), "")
        row.update(item, record_id=f"P{i:02}", source_id="pilot", split="development",
                   theorem_family_id=f"md-{item['number']}" if "number" in item else f"stress-{i}")
        records.append(row)
    if any((folder / name).exists() for name in ("pilot.csv", "pilot_phrases.csv")):
        raise FileExistsError("Choose a fresh migration destination")
    write(folder / "pilot.csv", "pilot", records)
    write(folder / "pilot_phrases.csv", "pilot_phrases", phrases)
    if restore(folder) != original:
        raise ValueError("Pilot differs after migration")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    migrate(parser.parse_args().folder)
