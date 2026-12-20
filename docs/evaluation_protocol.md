# Frozen evaluation protocol

[Release hashes](../data/reference/phase1_5.lock.json) · [leakage checker](../scripts/check_data_leakage.py) · [external selection](../scripts/freeze_mathdb.py)

## Sampling units

A synthetic unit is a typed AST with eight realizations. A family merges all five domain instantiations. Testing reserves exactly the five patterns

```text
∃ x : D, ∀ y : D, y > x
∃ x : D, ∀ y : D, y < x
∃ x : D, ∀ y : D, y = x
∃ x : D, ∀ y : D, y ≤ x
∃ x : D, ∀ y : D, y ≥ x
```

D ranges over Nat, Pos, Int, Rat and Real. Pos lowers to guarded Nat. The reverse quantifier prefix ∀∃ occurs in training. The component comparisons and both quantifiers occur there. Every ∃∀ pattern is excluded from both training and validation, irrespective of wording or domain.

Validation holds the single existential patterns x+1 ≠ 3, 2x > 5, x² ≤ 9, (x > 1 ∧ x < 4) and (x > 1 ∨ x < 4). The other 22 families are training. An early draft separated near-identical comparison variants. The final split groups those variants and was frozen before any model fitting.

| Split | Families | Typed structures | Main prompts |
|---|---:|---:|---:|
| Training | 22 | 110 | 880/1,280 (68.75%) |
| Validation | 5 | 25 | 200/1,280 (15.625%) |
| Testing | 5 | 25 | 200/1,280 (15.625%) |

## Six reporting categories

1. **Unseen wording.** The 25 additional testing/paraphrases.csv prompts use a fixed-witness construction absent from training. Match each to its main record ID before the hyphen. Compare with the 200 regular prompts on the same 25 structures. This is a paired stress test confounded by structural novelty.
2. **Unseen structures.** Report the main ∃∀ test by domain and relation. A classifier can exploit the narrow family distribution. Avoid generalization claims beyond this design.
3. **Unseen theorem families.** Group by 5 held-out synthetic families and separately by 30 external source problem identifiers. These are different populations.
4. **External statements.** Score against the pinned declarations only when a legitimate independent input exists. There are zero original MathDB English prompts in this release. Do not infer English from Lean and then report it as source prose.
5. **Ambiguity and missing context.** Use 10 ambiguity and 36 missing-context cases, with four clear but unsupported controls. Only 32 rows permit reuse within the same source_context_id. Do not transfer a convention between series A and B. Resolutions are blank where no answer exists. Low confidence is a future model measurement and has no fabricated examples. No clarification memory or human answers were produced.
6. **Mutation detection.** Report by edit type and by parent, separately from semantic equivalence. Eight pairs carry mathematical evidence. The rest only test whether the changed structure is visible. Exclude all diagnostic rows from fitting.

Categories overlap. Never sum these scores or pool synthetic and external results. For future uncertainty intervals, resample families rather than individual wordings. Five held-out families give little precision.

## External selection before looking at answers

Use the [benchmark manifest](https://github.com/mathdb-lean/problems/blob/924bd70ab97fcf6f1eda41dac7ee1be7e0bc8bda/benchmark.json) with the SHA-256 in freeze_mathdb.py. Restrict to Formal Conjectures proof-shaped entries named E followed solely by digits with matching erdos question_id. This avoids pilot OEIS, subparts and separate prove/refute variants. Rank by SHA-256 of the UTF-8 string ScopeLean15/ followed by the key. Select the first 30. Lookup paths use the manifest's mathdb_number, which can differ from the Erdős number. No selection by solvability, statement length or future parser success was used.

The importer verifies each LF-normalized source hash against the manifest prefix, retains the full digest and extracts the final Target declaration. All 30 records matched a second extraction. The source problem ID is a family proxy. Different Erdős questions can still be mathematically related, and most require surrounding definitions. The sample is independent of pilot IDs and collection, with no claim of a representative sample of MathDB or independence from third-party model pretraining.

## Leakage audit and access

The frozen run found no cross-split family, template, alpha-normalized AST, Lean, or normalized English identity violations. The checker also rejected pilot and external alias collisions, duplicate source problem identifiers, repeated target hashes or bodies, and exact diagnostic-tree overlap with the main release. Alias rules recognize MathDB numbers, Erdős and OEIS upstream locators and IMO year/question. No other benchmark collections were imported. These checks cannot decide arbitrary mathematical equivalence across repositories.

Lowercased word and symbol token bigrams with Jaccard similarity at least 0.80 produced zero cross-group candidates in the main prompts, additional wording and other English from elementary, pilot, Olympiad and clarification tables. Other English is one pooled group. This scan excludes diagnostic pairs and external Lean bodies. It can miss synonyms, variable renamings in English, translated problems and short statements. Review source aliases manually before adding collections. Shared basic phrases are intended. Never train on the complete development tree, the contrast examples or the full master CSV.

Run `python -m scripts.create_splits data/raw/blind` after validation. It checks the lock and produces training rows with labels under fit and three shuffled lists of English strings under infer. Only pass the relevant strings to the future translator. Run that process in a separate environment with no project or reference access. The exporter separates content but cannot enforce OS permissions itself. Store predictions before joining references in a separate scoring process. The fixed seed 151 reproduces ordering. Future external English inputs need their own blind release.

The lock covers nine benchmark, input and review files. It detects drift, not malicious replacement of both files and hashes. Do not regenerate the lock to silence an error. Version subsequent revisions separately.
