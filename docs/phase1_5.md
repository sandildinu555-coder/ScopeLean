# ScopeLean Phase 1.5 research report

19 December 2026 · feature/two-stage-autoformalization · local research release

The main result is a reproducible test of quantifier order. A future model can learn from statements where the witness depends on an input. The test asks it to recognize one fixed witness that must work for every input. No model was trained, the pilot translator was unchanged and no improvement in translation performance has been measured.

## Inventory

| Measure | Phase 1 | Phase 1.5 |
|---|---:|---:|
| Vocabulary entries | 215 | 348 |
| Distinct normalized phrases | 213 | 343 |
| Vocabulary categories | 41 | 43 |
| Contrast examples with counterexamples | 0 | 14 |
| Elementary propositions | 10 | 50 |
| Lean proofs of those propositions | 9 | 49 |
| Lean refutations of false controls | 1 | 1 |
| Real IMO records | 2 | 12 |
| Development MathDB targets | 9 | 9 |
| Separately selected MathDB targets | 0 | 30 |
| Pilot inputs | 24 | 24 |
| Source registry entries | 12 | 12 |
| semantic_errors.csv rows | 15 | 30 |
| Generated controlled mutations | 0 | 120 |
| Clarification cases | 0 | 50 |
| Synthetic typed structures | 0 | 160 |
| Main English realizations | 0 | 1,280 |
| Additional held-out wordings | 0 | 25 |

The 160 structures belong to 32 domain-independent families. There are 1,305 generated English prompts across both wording sets. Fifteen of the 30 semantic_errors rows are English annotations of existing mutation IDs. The combined count is 135 distinct pairs including the 15 legacy cases. No synthetic or AI-assisted record is labeled human-reviewed.

## What the checks established

* **Elementary data.** Lean 4.19.0 elaborated 50/50 definitions. It checked proofs of 49 true propositions and a proof of the negation of B10. These are 50 kernel-checked proof terms when counting the refutation. No independent human verification of English correspondence, new upstream theorem proof or independent semantic review is claimed. A first attempt at B32 used an unavailable Int.add_neg_cancel name. An integer arithmetic proof with omega passed.
* **Generated data.** All 1,280 rows and 120 pairs matched regeneration. Restricted Lean readback recovered the lowered structure on both sides of every mutation and all main rows. Lean compiled 96/160 unique main propositions, covering 768 English rows. All 96 attempted passed, 0 failed. The 64 rational and real structures were outside this core environment. Equivalent paraphrase rows were not compiled repeatedly.
* **Mutations.** Of 240 side declarations, 232 were attempted and passed, 0 failed. Those 232 include reused expressions and correspond to 192 distinct Lean strings. Eight uniqueness originals using ∃! were excluded. Eight dependency edits had an unused variable warning. The first runner classified warnings as failures (320 clean, 8 warnings). The corrected runner records exit status and warnings separately. [First log](../experiments/phase1_5/lean.json) · [corrected log](../experiments/phase1_5/compilation.json). In total the corrected batch passed 328/328 attempted declarations including main and mutation sides.
* **Original pilot.** Nine controlled and four short drafts were emitted, with no stress drafts. The original 13 abstracted comparisons passed again. Three mutations compiled and failed definitional equality as expected. No original conjecture proof follows from those checks.
* **Leakage.** The final 880/200/200 split passed identity checks. No cross-group token-bigram candidate met the 0.80 threshold. The 30 external declarations have distinct question IDs and verified source hashes. There are no independent original MathDB English inputs yet. See the [evaluation protocol](evaluation_protocol.md) for exact holdouts, access rules and missed-overlap risks.

## Data quality and remaining uncertainty

The [audit](dataset_audit.md) records corrections and the recovery snapshot. Key issues included “any” in questions, congruence versus remainder, ambiguous null sets, nonincreasing weights, and an off-by-one risk in a sequence prompt. A first split placed closely related comparisons on opposite sides. The regrouped version holds out the entire ∃∀ prefix. An earlier template generated “for all rational number x.” That construction was removed. One successful example is “For each real number x, there is at least one real number y such that y > x.” See the [generation method](data_generation_methodology.md) for rejected trees and limits.

The [28-row review sample](../data/reference/review_sample.csv) selects one representative per populated split, domain and difficulty cell. It favors the first template by ID. Additional validation across wording variants is needed. Check domain, guard, direction and witness dependence before marking semantic status. No human review time or intervention efficiency has been measured.

Some generated propositions are false, tautological or have redundant restrictions. The two-stage research question remains open. Eight diagnostic inequivalence labels use explicit witnesses. No conclusion about equivalence is assigned solely from compilation. No real IMO signature or MathDB declaration was locally compiled in its original project. No official paper collection was redistributed. See [source registry](../data/sources.csv) and [attribution](../data/licenses/ATTRIBUTION.md).

## Reproduction and resources

Windows 11 x64, eight logical processors visible, portable CPython 3.12.10, pytest 8.4.2 and Lean 4.19.0 commit 6caaee842e94. The corrected generated batch took 4.64 seconds with one Lean worker, 200,000 heartbeats and a 60-second per-process timeout. The original warning-isolation run took 118.5 seconds because it retried subsets. No GPU training, paid API or model call. Peak memory and energy were not measured. Compiler checks use fixed trusted source or locally regenerated expressions, with no external CSV code execution. There is no OS memory sandbox.

Use [Windows setup](phase1.md) with Python and Lean on PATH. From the root, use fresh output paths.

```powershell
python -X utf8 scopelean.py --pilot
python -m scripts.validate
python -m scripts.validate_mathematics --compile-log data-check.json
python -m scripts.check_data_leakage
python -m scripts.create_splits data/raw/blind
python -m pytest -q -ra
```

The final test suite passed **37 tests, 0 failures, 0 skips** including both Lean checks. Without Lean, compiler tests skip. The generators and configuration examples are in the methodology. For local pinned repositories use the Phase 1 checkout instructions, then run

```powershell
python -m scripts.validate --mathdb reference --imo mathlib4/Archive/Imo
python -m scripts.freeze_mathdb reference
python -m scripts.freeze_mathdb reference --output data/raw/external-copy.csv
python -X utf8 scopelean.py --audit reference --imo mathlib4/Archive/Imo
```

The first freeze_mathdb command lists required files without reading the answers. The second requires benchmark.json and the selected source files. The legacy audit requires a trusted checkout. The original Phase 1 report describes the historical sample size, while the current Olympiad importer extracts all 12 signatures.

## Recommended Phase 2 sequence

1. Have a reviewer assess the stratified sample and the wording variants. Resolve source-independent conventions first and record scoped exceptions separately.
2. Build a constrained English parser for binders, comparisons and guards using training data only. Compare alpha-normalized trees and log binding, domain and assumption errors separately. Keep the fixture generator independent.
3. Use validation to distinguish missing context, genuine ambiguity and unsupported grammar. Collect actual reviewer responses before estimating benefits from clarification reuse.
4. Freeze the parser before opening test results. Compare direct and staged translation on the same inputs. Obtain authorized independent English statements and matching upstream toolchains before external scoring.

Work stops at Phase 1.5 for review. No translation-engine changes, model training, commit or push.
