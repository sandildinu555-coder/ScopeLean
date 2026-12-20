"""Select by metadata alone, then extract answer bodies offline from pinned files."""
import argparse
import hashlib
import json
import re
from pathlib import Path

from scripts.datasets import write, SCHEMAS
from scripts.import_mathdb import COMMIT

MANIFEST = "4186051db73b1935744cbbf9a3114ae449ee903bc94d935c61a0bf10060bb1b8"
SCHEMAS["external"] = ("target_id mathdb_id theorem_family_id question_id source_locator "
                       "statement_id target_hash reference_file_path reference_commit "
                       "source_sha256 reference_lean reference_type source_id split")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def select(folder: Path):
    raw = (folder / "benchmark.json").read_bytes()
    if digest(raw) != MANIFEST:
        raise ValueError("Wrong benchmark revision")
    problems = json.loads(raw)["problems"]
    keys = [k for k, p in problems.items() if re.fullmatch(r"E[0-9]+", k)
            and p["shape"] == "proof" and p["source"] == "formal-conjectures"
            and p["question_id"] == "erdos:" + k[1:]]
    for key in sorted(keys, key=lambda k: digest(("ScopeLean15/" + k).encode()))[:30]:
        number = problems[key]["mathdb_number"]
        yield key, problems[key], f"problems/formal-conjectures/{number}/{key}.lean"


def extract(folder: Path):
    rows = []
    for key, meta, path in select(folder):
        raw = (folder / path).read_bytes().replace(b"\r\n", b"\n")
        if not digest(raw).startswith(meta["target_hash"]):
            raise ValueError(f"{key}: source hash does not match pinned manifest")
        target = raw.decode().rsplit("abbrev Target", 1)
        if len(target) != 2 or "end Problem" not in target[1]:
            raise ValueError(key)
        rows.append(dict(target_id=key, mathdb_id=meta["mathdb_number"], theorem_family_id=meta["question_id"],
                         reference_commit=COMMIT, reference_file_path=path, source_id="mathdb",
                         reference_type="target_declaration", split="external",
                         reference_lean="abbrev Target" + target[1].split("end Problem")[0].rstrip(),
                         source_sha256=digest(raw),
                         **{k: meta[k] for k in ("question_id","source_locator","statement_id","target_hash")}))
    if len(rows) != 30 or len({r["target_hash"] for r in rows}) != len(rows):
        raise ValueError("Unexpected count or duplicate")
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.output:
        write(args.output, "external", extract(args.folder))
    else:
        for _, _, path in select(args.folder):
            print(path)
