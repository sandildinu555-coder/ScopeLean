# ScopeLean research report, Phases 0 and 1

19 December 2026 · Windows x64 · branch `feature/two-stage-autoformalization` · base `fe0b07995540f8569a25f9cc4e64385b2a2aca0c`

## Findings

The original pilot is reproducible. Migration preserved the complete decoded JSON object and the original file. All data is for development. There is no independent test score, human study or model training in this release. Codex assisted with implementation, examples, annotations and tests. No new record has human approval.

| Table in data/ | Rows | What they represent |
|---|---:|---|
| pilot.csv | 24 | 9 controlled, 9 short, 6 stress. Includes drafts and review reasons |
| pilot_phrases.csv | 16 | Original phrase labels, with seven observed counts. A blank count means unmeasured |
| vocabulary.csv | 215 | 213 normalized phrases, 41 categories, including the 16 pilot phrases |
| basic_mathematics.csv | 10 | 10 elaborated Lean propositions, 9 proofs of the stated propositions, 1 proof of a negation |
| olympiad.csv | 2 | IMO 2019 Q1 and 2020 Q2 task summaries and Mathlib signatures |
| mathdb_evaluation.csv | 9 | Original Target bodies from 7 MathDB records already used in the pilot |
| semantic_errors.csv | 15 | Synthetic pairs of intended and altered formulas, detection pending |
| sources.csv | 12 | 10 external resources, the local pilot and synthetic material |

There are 10 elementary statements and 2 competition tasks in addition to the pilot. Do not add the nine targets to the 18 paraphrases as independent problems. The 15 error pairs are diagnostic fixtures. Some deliberately contain free variables or require Mathlib.

### Phase 0 reproduction

The original tracked files were README.md, dataset.json and scopelean.py. The diagram and IDE settings were local. The test entry points were `--pilot` and `--audit`. See the [recorded output and original SHA-256](../experiments/baseline/phase0.txt). The pilot and JSON comparison ran before branching. The audit ran on the unchanged code after obtaining the pinned dependencies. Both checks were repeated after migration.

| Group | Automatic drafts | Automatic abstentions | Selective referrals | Full referrals before approval |
|---|---:|---:|---:|---:|
| Controlled | 9/9 | 0/9 | 0/9 | 9/9 |
| Short | 4/9 | 5/9 | 5/9 | 9/9 |
| Stress | 0/6 | 6/6 | 6/6 | 6/6 |
| Total | 13/24 (54.2%) | 11/24 (45.8%) | 11/24 (45.8%) | 24/24 (100%) |

Lean 4.19.0 accepted 13/13 emitted draft comparisons by definitional equality, covering nine distinct targets. The audit substitutes typed sequence parameters for definitions and checks only the right side of O113019's verdict equivalence. The CSV preserves the entire verdict expression. The audit establishes neither the original conjectures nor correctness of the English annotations. The three altered declarations elaborated and failed all three equality checks. Failure of `rfl` by itself leaves mathematical equivalence unresolved.

A failed parse can mean a missing domain, an unclear index, a typo or a grammar limitation. The pilot combines these causes. Its counts cannot estimate unnecessary interventions or generalization. It uses restricted comparisons, one-letter binders and a small bigram suggestion model. The expanded vocabulary does not change parsing.

### What was verified

[Elementary.lean](../data/reference/Elementary.lean) contains ten explicit proposition definitions. For B01–B09 Lean checked a proof of each proposition. For B10 the claim says every natural exceeds itself. Substituting zero yields a contradiction, so Lean checked a refutation. B10 has statement_verified=true and proof_verified=false. These flags concern the formal expressions. English correspondence remains unreviewed. Sets in B08 are predicates. The examples use core Lean so they can run without the upstream Mathlib projects.

The final suite passed 13/13 tests including Lean. Both importers reproduced byte-identical CSVs on a second run. Lean's Windows binary rejected the optional -M and -T settings as unknown configuration parameters during setup. The elementary test uses one thread, a heartbeat budget and a 30-second subprocess timeout in a temporary directory. There is no OS memory sandbox. Only run trusted Lean source. Importers never invoke Lean or run code from a CSV.

## Sources, rights and gaps

The [registry](../data/sources.csv) records URLs, exact imported revisions, access date, formats, licenses and toolchains. The [attribution notes](../data/licenses/ATTRIBUTION.md) cover the extracted material. The two source websites were reachable. Redistribution rights for their original question collections were not established. No official paper, complete problem collection or official solution was copied.

* [MathDB Lean snapshot](https://github.com/mathdb-lean/problems/tree/924bd70ab97fcf6f1eda41dac7ee1be7e0bc8bda) uses Lean 4.34.1. The stored bodies depend on surrounding definitions, and one on a verdict parameter. No complete upstream build or proof check was performed. [MathDB](https://mathdb.com/) original English was not imported. Pilot English consists of rewrites. [Formal Conjectures](https://github.com/google-deepmind/formal-conjectures/tree/e04cc601840dd7a37f89b821a67f3a9e3c38d9c3/FormalConjectures/OEIS) shares the OEIS lineage and must be checked for overlap.
* [Mathlib4 IMO archive](https://github.com/leanprover-community/mathlib4/tree/5318d0d18f53ecc81b2eb95f2ee316198d1e29e5/Archive/Imo) uses Lean 4.38.0-rc2 at this revision. The original phrase counter found 26 occurrences across 12 files including comments. Each sampled file contains a formal solution accessible at its source_locator. The stored signature omits theorem keywords and proof. The 2019 characterization reveals the answer, so keep it out of inference. English summaries depend on the adjacent formula. Neither sample has an independently reviewed symbolic reference or a locally compiled Mathlib proof.
* The [official IMO archive](https://www.imo-official.org/problems/) provides a discovery route. The table below describes only filenames matching the pilot filter. A dash means no matching file or no import. All questions outside the two imports and all official solutions are absent locally. This is not an inventory of every official paper.

| Year | Mathlib question numbers observed | Imported |
|---|---|---|
| 2017–2018 | — | — |
| 2019 | 1, 2, 4 | 1 |
| 2020 | 2 | 2 |
| 2021 | 1 | — |
| 2022–2023 | — | — |
| 2024 | 1, 2, 3, 5, 6 | — |
| 2025 | 3 | — |
| 2026 | 5 | — |

[miniF2F](https://github.com/facebookresearch/miniF2F) and [ProofNet](https://github.com/zhangir-azerbayev/ProofNet) were inspected only. Their original Lean projects target 3.42.1 and 3.50.3 respectively. Future use needs compatibility checks, underlying text permissions and preserved benchmark splits. [Mathematics in Lean](https://leanprover-community.github.io/mathematics_in_lean/) and [Theorem Proving in Lean 4](https://lean-lang.org/theorem_proving_in_lean4/) are reference resources only.

## Reproduction in PowerShell

Use Python 3.12 and Lean 4.19.0 on PATH from the repository root. This run used portable CPython 3.12.10 and Lean 4.19.0 (6caaee842e94) in temporary storage because neither was configured on PATH. pytest 8.4.2 is the only direct test dependency. The scripts themselves use the standard library.

```powershell
py -3.12 -m venv .venv
$python = ".\.venv\Scripts\python.exe"
$env:PYTHONUTF8 = "1"
& $python -m pip install -r requirements.txt
lean --version
& $python scopelean.py --pilot
& $python -m scripts.validate
& $python -m pytest -q
& $python -m scripts.migrate_dataset data/raw/pilot-copy
```

If Lean is missing the compiler test skips. Check the skip count. The original JSON stays available for recovery and the legacy CLI. CSV is the editable data layer. Use UTF-8 with BOM, import spreadsheet columns as text and retain quoted commas, line breaks and mathematical symbols. Review external cells as data before opening them in spreadsheet software. Normalization uses NFC, case folding and whitespace collapse for lookup. The original text retains case.

For optional reproduction from trusted local checkouts, follow the README for MathDB and use the Mathlib commit below. The run used the 9 and 12 relevant raw files at these revisions. No full checkout is necessary if the same paths are available. The importers check SHA-256 after normalizing CRLF to LF. Outputs require fresh filenames.

```powershell
git clone --filter=blob:none --no-checkout https://github.com/leanprover-community/mathlib4.git mathlib4
git -C mathlib4 sparse-checkout set Archive/Imo
git -C mathlib4 checkout 5318d0d18f53ecc81b2eb95f2ee316198d1e29e5
& $python -m scripts.import_mathdb reference data/raw/targets.csv
& $python -m scripts.import_olympiad mathlib4/Archive/Imo data/raw/imo.csv
& $python -m scripts.validate --mathdb reference --imo mathlib4/Archive/Imo
& $python scopelean.py --audit reference --imo mathlib4/Archive/Imo
```

The legacy audit compiles extracted expressions. Use only the trusted snapshot. Plain validation is offline and checks schemas, source links, duplicate IDs and normalized English, vocabulary senses, development membership, pilot fidelity and consistency with the Lean file. Optional flags additionally compare the saved references with fresh extractions. These checks cannot detect all paraphrases, validate arbitrary new proofs or establish semantic correctness.

For authorized local transcriptions use the olympiad.csv header with source_id=imo, competition=IMO, year, problem_number, english_problem, source_locator and license or permission basis. Leave unavailable fields empty. Run `python -m scripts.import_olympiad input.csv local.csv --authorized-local-csv`. The output goes to ignored data/raw/local.csv with quarantine status. The flag does not grant rights. Do not merge local text into a release without review.

## Change inventory and review decisions

* Modified README.md to link this report and remove a command that could overwrite dataset.json. No changes to scopelean.py, dataset.json, the diagram or IDE files.
* Added .gitignore, .gitattributes, requirements.txt, pyproject.toml, experiments/baseline/phase0.txt and docs/phase1.md.
* Added the eight tables listed above, data/reference/Elementary.lean, data/reference/sha256.json and data/licenses/{ATTRIBUTION.md, LICENSE, NOTICE, mathlib.LICENSE}.
* Added scripts/{datasets, migrate_dataset, pinned, import_mathdb, import_olympiad, validate}.py and tests/test_data.py.

Before Phase 2, review the context-sensitive vocabulary and error pairs. For example, “either P or Q” can permit both or require exactly one. The Lean templates contain placeholders and may need imports. Decide whether the first grammar should include real numbers and how to represent starting indices. Independently review each English–formula pairing and group related OEIS and IMO records before defining held-out splits. No independent evaluation set has been frozen. Work stops here for review.
