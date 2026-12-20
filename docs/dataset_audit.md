# Phase 1.5 dataset audit

## Scope and recovery

The baseline was the local Phase 1 working tree on 19 December 2026. Git's base commit fe0b07995540f8569a25f9cc4e64385b2a2aca0c predates that work. The [snapshot](../data/reference/phase1/) preserves the five edited CSV tables and the original Lean file. The other baseline tables, dataset.json, scopelean.py, original tests and baseline log stayed in place. The previous Git ignore pattern for reference directories also hid the research references. It now applies to the root checkout only.

A separate Python csv.DictReader pass counted the original records. I inspected the vocabulary grouped by phrase and sense, checked the mathematical content of each small table, traced pilot IDs to references, compared the local pinned extractions and ran the existing validator. This was AI-assisted inspection. No human review is implied.

| Original table | Rows | Findings and action |
|---|---:|---|
| vocabulary | 215 | 213 distinct normalized strings in 41 categories. Two repeated phrases have distinct senses |
| basic_mathematics | 10 | Nine positive proofs and one refutation. Recompiled all definitions |
| olympiad | 2 | Two signatures, neither self-contained. Both summaries need the adjoining formula |
| mathdb_evaluation | 9 | Seven problem numbers, three targets on 406210. No original English or proof |
| semantic_errors | 15 | Includes invalid expressions, scope errors, and changes preserving truth |
| sources | 12 | Ten external entries plus pilot and synthetic. Updated usage for archive, mathdb and synthetic |
| pilot | 24 | Nine controlled, nine related short, six stress. Thirteen drafts and eleven referrals |
| pilot_phrases | 16 | Seven measured counts totaling 26 matches. Remaining cells mean unmeasured |

## Corrections and judgment calls

* V007 “any” now requires free choice in an assertion. V260 records an existential question. “Is there any even prime?” asks for a witness.
* V017 “there are” lacks a cardinality constraint. Its simple existential reading is now restricted to unspecified positive counts. Explicit counts need separate structure.
* V110 makes the binary type requirement of union explicit. V118 now distinguishes empty sets from measure-zero sets. A separate measure-theory sense was added. V138 requires a convention for whole numbers. V156 “not negative” requires a linear order. V186 distinguishes remainder from congruence. The original inclusive/exclusive disjunction and two modulus readings were retained.
* New entries give “if” the context Q if P and “only if” the context P only if Q. Both normalize to P → Q with the indicated slots. Matching only the words would lose direction. See [14 contrast cases](../data/vocabulary_contrasts.csv). Lean column values are contextual snippets with placeholders, imports and typeclass assumptions. They have no standalone compilation label.
* The 2020 Q2 summary now says nonincreasing to allow equality among adjacent weights. The mathematical inequality was already correct. An initial 2019 Q2 extraction selected an auxiliary result. The importer now targets the final named theorem with all hypotheses. The ten additional signatures remain uncompiled. Geometry and game summaries rely particularly heavily on the original source context.
* E07 and E08 now specify natural-valued sequences. E14 previously described an index set beginning at one while the Lean type used all naturals. It now says the sequence starts at zero and restricts the claim to indices at least one. E15 explicitly binds n and its witness m. No original Lean expression was changed.
* E02 and E06 deliberately leave a variable unbound. E09 is false but correctly expresses uniqueness. Both sides of E11 are true on naturals despite the grouping error. E13 needs Real and a different division instance. These records do not provide a general inequivalence oracle.
* Pilot sequence definitions were abstracted and O113019 only checked after its verdict connective. Some short inputs omit assumptions and some have clear meanings beyond the grammar. Original output and labels are retained for reproducibility. No pilot draft is a gold reference.
* The seven pilot families, including the three targets from one score sequence, are development only. The synthetic successor family resembles B01. E01, E07 and E08 also resemble pilot concepts. Pooling all CSVs as training data would invalidate the split.

## Sources and availability

[Source registry](../data/sources.csv) · [licenses and changes](../data/licenses/ATTRIBUTION.md)

The [official IMO archive](https://www.imo-official.org/problems/) was accessible. No redistribution right for the paper collection was assumed. The pinned [Mathlib archive](https://github.com/leanprover-community/mathlib4/tree/5318d0d18f53ecc81b2eb95f2ee316198d1e29e5/Archive/Imo) supplied Apache-licensed signatures and source paths to the associated proofs. AI summaries describe the tasks. No official solution collection was copied.

| Year | Imported questions |
|---|---|
| 2017, 2018 | None |
| 2019 | 1, 2, 4 |
| 2020 | 2 |
| 2021 | 1 |
| 2022, 2023 | None |
| 2024 | 1, 2, 3, 5, 6 |
| 2025 | 3 |
| 2026 | 5 |

These are the 12 matches under the original filename filter. Unlisted questions have no entry here. This says nothing about other archives or full competition coverage.

The [MathDB repository](https://github.com/mathdb-lean/problems/tree/924bd70ab97fcf6f1eda41dac7ee1be7e0bc8bda) and its benchmark manifest were available. The new extracts retain Target declarations and omit surrounding definitions. MathDB's upstream toolchain is 4.34.1 and the Mathlib archive uses 4.38.0-rc2. Neither was built. Original MathDB website prose was not imported. Formal Conjectures is an upstream source shared by both pilot and external records. Its aliases must travel with the data. miniF2F and ProofNet remain unimported Lean 3 sources. Mathematics in Lean and Theorem Proving in Lean 4 remain reference material. See Phase 1 for the compatibility checks. Blank publication years indicate no single confirmed publication year for the registered resource.
