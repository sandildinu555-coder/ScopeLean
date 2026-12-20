import json
import shutil
import subprocess
import sys

import pytest

from scripts.datasets import DATA, ROOT, read, write
from scripts.import_olympiad import stage_local
from scripts.migrate_dataset import migrate, restore
from scripts.pinned import pinned
from scripts.validate import compare_import, validate


def test_baseline_and_migration(tmp_path):
    original = json.loads((ROOT / "dataset.json").read_text(encoding="utf-8"))
    command = [sys.executable, "-X", "utf8", str(ROOT / "scopelean.py")]
    subprocess.run(command + ["--pilot"], check=True, timeout=30)
    assert json.loads(subprocess.check_output(command + ["--dataset"], timeout=30)) == original
    migrate(tmp_path)
    assert restore(tmp_path) == original == restore(DATA)
    with pytest.raises(FileExistsError):
        migrate(tmp_path)


def test_release():
    counts = validate()
    assert counts["pilot"] == 24
    assert counts["semantic_errors"] >= 15
    vocab = read(DATA / "vocabulary.csv", "vocabulary")
    assert len({r["normalized_phrase"] for r in vocab}) >= 150
    assert len({r["category"] for r in vocab}) >= 40
    assert len({r["mathematical_symbol"] for r in vocab if r["english_phrase"] == "either P or Q"}) == 2
    references = read(DATA / "mathdb_evaluation.csv", "mathdb_evaluation")
    assert any("verdict ↔" in r["reference_lean"] for r in references)


def test_csv_preservation(tmp_path):
    path = tmp_path / "sample.csv"
    rows = read(DATA / "vocabulary.csv", "vocabulary")[:1]
    rows[0]["english_phrase"] = '∀ x, "quoted"\r\nnext line\nℕ'
    write(path, "vocabulary", rows)
    assert read(path, "vocabulary") == rows
    with pytest.raises(FileExistsError):
        write(path, "vocabulary", rows)
    path.write_bytes(path.read_bytes()[3:])
    with pytest.raises(ValueError, match="BOM"):
        read(path, "vocabulary")


@pytest.mark.parametrize("table,field,value", [
    ("basic_mathematics", "source_id", "unknown"),
    ("basic_mathematics", "lean_proof", "by sorry"),
    ("pilot", "split", "test"),
    ("mathdb_evaluation", "reference_commit", "main"),
    ("olympiad", "problem_id", "IMO-2020-2"),
    ("vocabulary", "normalized_phrase", "wrong"),
])
def test_corruption(tmp_path, table, field, value):
    folder = shutil.copytree(DATA, tmp_path / "data", ignore=shutil.ignore_patterns("raw"))
    path = folder / f"{table}.csv"
    rows = read(path, table)
    rows[0][field] = value
    path.unlink()
    write(path, table, rows)
    with pytest.raises(ValueError):
        validate(folder)


def test_modified_source_rejected(tmp_path):
    path = tmp_path / "Imo2019Q1.lean"
    path.write_text("unexpected", encoding="utf-8")
    with pytest.raises(ValueError, match="modified"):
        pinned(path)


def test_reference_drift():
    rows = read(DATA / "mathdb_evaluation.csv", "mathdb_evaluation")
    rows[0]["reference_lean"] = "True"
    with pytest.raises(ValueError, match="differs"):
        compare_import("mathdb_evaluation", rows)


def test_local_import(tmp_path, monkeypatch):
    monkeypatch.setattr("scripts.import_olympiad.DATA", tmp_path)
    rows = read(DATA / "olympiad.csv", "olympiad")[:1]
    rows[0].update(source_id="imo", source_locator="fixture", license="test only")
    write(tmp_path / "local.csv", "olympiad", rows)
    stage_local(tmp_path / "local.csv", tmp_path / "sample.csv")
    assert read(tmp_path / "raw/sample.csv", "olympiad")[0]["split"] == "quarantine"


@pytest.mark.skipif(not shutil.which("lean"), reason="Lean unavailable")
def test_elementary_lean(tmp_path):
    # Only compile the fixed, reviewed source file. Never interpolate CSV content.
    result = subprocess.run(["lean", "-j1", "-DmaxHeartbeats=200000",
                             str(ROOT / "data/reference/Elementary.lean")],
                            cwd=tmp_path, timeout=30, capture_output=True, encoding="utf-8")
    assert result.returncode == 0 and "warning" not in result.stdout, result.stdout + result.stderr
