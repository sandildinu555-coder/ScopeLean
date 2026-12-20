"""Strict, lossless CSV I/O for the Phase 1 schemas."""
import csv
import io
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
SCHEMAS = {
    "pilot": "record_id number key group input type math status lean reason theorem_family_id source_id split",
    "pilot_phrases": "english_phrase mathematical_symbol count source_id count_source_id",
    "vocabulary": "phrase_id english_phrase normalized_phrase mathematical_symbol lean_syntax category required_context ambiguity_notes source_id verification_status",
    "basic_mathematics": "record_id theorem_family_id english_statement mathematical_statement lean_statement informal_proof lean_proof domain mathematical_topic truth source_id source_locator statement_verified proof_verified semantic_review_status split",
    "olympiad": "problem_id theorem_family_id competition year problem_number english_problem mathematical_representation lean_statement mathematical_topic source_id source_locator source_sha256 license annotation_method verification_status split",
    "mathdb_evaluation": "target_id mathdb_id theorem_family_id reference_lean reference_file_path reference_commit reference_type source_id source_sha256 split",
    "semantic_errors": "error_id original_statement correct_representation incorrect_representation correct_lean incorrect_lean error_type explanation expected_detection actual_detection review_question source_id split",
    "sources": "source_id source_name source_url source_type author publication_year license access_date repository_commit local_path usage verification_notes",
}


LEGACY = tuple(SCHEMAS)
SCHEMAS.update({
    "synthetic_mathematics": "record_id theorem_family_id template_id english_statement mathematical_statement latex_statement structured_ast lean_statement mathematical_domain logical_operators quantifier_depth variable_count difficulty generation_method source_type verification_status split",
    "mutations": "mutation_id parent_id original_ast mutated_ast original_mathematics mutated_mathematics original_lean mutated_lean mutation_type expected_difference verification_method semantic_relationship counterexample_if_available split",
    "clarifications": "record_id source_context_id original_statement ambiguity_type candidate_interpretation_1 candidate_interpretation_2 clarification_question expected_response_type resolved_mathematics applicable_scope reusable_clarification verification_status",
    "inputs": "record_id english_statement",
    "contrast": "phrase example counterexample explanation",
})


def read(path: Path, schema: str) -> list[dict[str, str]]:
    raw = path.read_bytes()
    if not raw.startswith(b"\xef\xbb\xbf"):
        raise ValueError(f"{path}: missing UTF-8 BOM")
    reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
    if reader.fieldnames != SCHEMAS[schema].split():
        raise ValueError(f"{path}: unexpected header")
    rows = list(reader)
    for i, row in enumerate(rows, 1):
        if None in row or None in row.values() or any("\0" in v or "�" in v for v in row.values()):
            raise ValueError(f"{path}: malformed record {i}")
    return rows


def write(path: Path, schema: str, rows: list[dict]) -> None:
    """Validate in memory before exclusively creating a new file."""
    buf = io.StringIO(newline="")
    fields = SCHEMAS[schema].split()
    writer = csv.DictWriter(buf, fields)
    writer.writeheader()
    for row in rows:
        if set(row) != set(fields) or None in row.values():
            raise ValueError(f"{schema}: incomplete row")
        writer.writerow(row)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as stream:
        stream.write(buf.getvalue().encode("utf-8-sig"))
    if read(path, schema) != [{k: str(v) for k, v in row.items()} for row in rows]:
        raise ValueError(f"{path}: round trip failed")
