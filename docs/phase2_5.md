# ScopeLean Phase 2.5 · Language and clarification

**Phase 2.5 matched 34 of 40 fresh translation references. Phase 2 matched 20.** Both translated all 20 direct prompts. On the same mathematical claims expressed in less controlled English, Phase 2.5 matched 14/20 and Phase 2 matched 0/20. Asking a relevant question improved more than the ability to use the answer.

[Fresh results by statement](../experiments/phase2_5/fresh/results.csv) · [Fresh metrics](../experiments/phase2_5/fresh/metrics.json) · [Simulated follow-ups](../experiments/phase2_5/simulated_followup.csv) · [Development results](../experiments/phase2_5/development/results.csv)

## Use the inspector

Run [Open-ScopeLean.cmd](../Open-ScopeLean.cmd) on Windows or use `python -m scripts.stage1_ui --open` from the project root. The server prints its loopback URL. Use Ctrl+C to stop a foreground session.

* Choose **Fixed witness** and switch between the two engines without changing the English. Expand the wording panel to see how Phase 2.5 expresses the sentence in the earlier grammar.
* Choose **Choose witness scope**. For “A real number b works for every real x, x < b,” the uniform reading is ∃ b ∈ ℝ, ∀ x ∈ ℝ, x < b. Allowing a different b per input yields ∀ x ∈ ℝ, ∃ b ∈ ℝ, x < b. The first claim is false and the second true. Neither is automatically substituted for the other.
* Choose **Interval endpoints** and compare the two sets of inequalities. Half-open intervals still require explicit inequalities.
* Choose **Unspecified logarithm**. Supplying a base removes the question but logarithmic expressions remain unsupported. This distinction matters when evaluating usefulness.

The form reuses current settings until cleared or another example is loaded. Only the four shared fields are passed to Phase 2. Additional conventions are available to Phase 2.5. The server stores no responses. There is no persistent clarification memory.

## What changed

[Phase 2.5 entry point](../stage25/__init__.py) · [Language rules](../stage25/language.py) · [Context checks](../stage25/context.py)

Phase 2.5 wraps the frozen Stage 1 engine. Before parsing, it looks for missing context and ambiguous phrasing. It can ask about indices, scalar domains, zero conventions, angle units, logarithm bases, monotonicity, parallel edges, division at zero, witness scope, endpoints, arithmetic grouping, negation and exclusive choices. It asks one question at a time. Explicit context can suppress a question without making the sentence translatable. Mathematical disjunction still defaults to inclusive. An instruction to choose objects may leave the allowed number of choices unclear.

The language rules recognize fronted witnesses, shared subjects, interval descriptions, sign restrictions, bounds on pairs, equations with unique solutions, words for arithmetic operations and selected sequence tails. For example, “From index fourteen onward, every entry of a is nonzero” yields ∀ n ∈ ℕ, n > 13 → a(n) ≠ 0 given a rational sequence indexed from zero. The strict threshold uses the discreteness of natural indices. The frozen type checker still checks binding and types. The output retains the task, symbolic formula, AST, dependency information and diagnostics. The new output adds a clarification topic and, where applicable, rewritten wording.

Limitations include one-letter names, English-specific patterns, one principal sequence named a, narrow arithmetic, context checks based on surface cues and no general pronoun resolution. The scalar menu supports naturals, integers, rationals and reals. A question can identify the need to consider complex numbers without being able to type complex expressions. Additional convention fields do not add support for trigonometry, logarithms, graph theory or division. No new Lean generation or proof work was undertaken.

## Evaluation design

1. Verified [63 preserved file checksums](../experiments/phase2_5/preserved.json), the previous parser and benchmark freeze and the original raw dataset lock. All earlier prompts became development or regression material, including the previous test and challenge sentences. Earlier results remain intact.
2. Fitted an independent, text-only topic classifier and ran the development comparison. Locked the [parser, scorer, worker and classifier](../experiments/phase2_5/freeze.json) before authoring the new examples.
3. Created [fresh prompts](../experiments/phase2_5/fresh_inputs.json) and a separate [answer key](../experiments/phase2_5/fresh_gold.json). Locked both [before prediction](../experiments/phase2_5/fresh_lock.json). The release has 40 translation prompts for 20 claims, 24 prompts with missing context or ambiguity, and 12 clear controls outside the supported grammar. All 76 English strings are unique. None crossed the 0.80 token-bigram Jaccard threshold against the previous development, synthetic and elementary English used in the check. No fresh translation AST matched a prior synthetic, pilot or challenge AST after the existing canonicalization. Each new tree appears twice deliberately. This does not exclude similar mathematical families or logically equivalent claims.
4. The [runner](../scripts/phase25.py) passed only text and context to a [prediction worker](../scripts/p25_worker.py) in a temporary directory with the two engines and classifier. It persisted predictions before loading the held-out gold for scoring. The earlier system accepts only its original context fields. Additional supplied conventions are available only to Phase 2.5. Integrity checks read file bytes for hashing. No answers are passed to the inference process. Engine and score hashes were rechecked after evaluation. No tuning followed the fresh run.

This is a small, AI-authored, post-freeze stress test. The author knew the grammar. It is not an independently sourced human benchmark, a test of completely unseen theorem families or a representative sample of MathDB. For example, T01 changes a familiar bound pattern. T19 overlaps conceptually with an earlier elementary commutativity example in a different domain. Treat each translation pair as one correlated unit. The challenge is descriptive and does not support a claim about population accuracy. No user feedback or model-generated paraphrase service was used.

## Fresh translation results

| Measure | Phase 2 | Phase 2.5 |
|---|---:|---:|
| Direct normalized matches | 20/20 (100%) | 20/20 (100%) |
| Verbal normalized matches | 0/20 (0%) | 14/20 (70%) |
| Both wordings matched | 0/20 pairs | 14/20 pairs |
| End-to-end structural accuracy | 20/40 (50%) | 34/40 (85%) |
| Automatic translation coverage | 20/40 (50%) | 34/40 (85%) |
| Quantifier order among translations | 20/20 | 34/34 |
| Ambient binder domains among translations | 20/20 | 34/34 |
| Structural mismatches among translations | 0/20 | 0/34 |
| Task tags, including deferrals | 40/40 | 40/40 |
| Questions on the translation set | 1/40 | 0/40 |
| Unsupported translation prompts | 19/40 | 6/40 |
| Mean per translation prompt | 298.09 µs | 664.88 µs |

The reference comparison renames bound variables, orients reversed inequalities and lowers positive domains. It checks the complete tree including guards and dependencies expressed by binder order. The task tag is scored separately. A mismatch would be inconclusive pending mathematical review. Zero observed structural mismatches does not certify all English interpretations. There was no independent human semantic error adjudication. The 12 unsupported controls and 24 clarification prompts have no translation gold. Including them gives 20/76 and 34/76 total emissions, which is not translation accuracy.

The overall mean across all three kinds of inputs was 259.50 µs for Phase 2 and 439.02 µs for Phase 2.5. Each row records the median of seven timed calls after a warm call on local Windows CPython 3.12.10. The worker alternated engine order. Timing covers interpretation and symbolic rendering, excluding startup, data loading, classifier prediction, UI, scoring and human time. New rules increase cost. These timings do not measure energy or interactive latency.

### What succeeded and what failed

T04v preserves a fixed integer witness before the universal variable in “A fixed integer t can be chosen so that each integer n is strictly below t plus six.” T07v expands “Each pair of rationals has a common lower bound in the rationals” into two universal inputs and one witness satisfying two inequalities. T08v recovers unique existence from an equation. T16v interprets exactly one of two conditions as exclusive disjunction, a different use of “exactly one.”

All six Phase 2.5 translation failures were abstentions on verbal prompts.

| ID | Missing construction |
|---|---|
| T11v | “Being at least three is necessary for …” requires converting two verbal clauses to predicates and orienting the implication. |
| T14v | “Whose sum with two” requires binding an implicit subject inside a relative clause. |
| T15v | “Dominate the successor … allowing equality” needs a fixed witness, a successor expression and a non-strict comparison. |
| T17v | “Precisely when its product with itself vanishes” needs equivalence, reflexive reference and equality to zero. |
| T18v | “Some real greater than eight has square below one hundred” nests a restriction and omits the variable. |
| T19v | “Independent of the order of the summands” needs mathematical knowledge of commutativity. |

The earlier parser emitted no verbal translations. Its only false clarification was T01v, where it treated the shared subject of a restricted integer phrase as an unused variable. Each parser message and reference ID is retained in the fresh results CSV.

## Clarification and routing

A correct topic means the emitted question was categorized as the expected missing convention or ambiguity. Phase 2 topic names were inferred from its question text. Phase 2.5 usually emits an explicit topic. A clear prompt needs no question even when its syntax is unsupported. These are proposed questions, not actual human interventions.

| Measure | Phase 2 | Phase 2.5 | Text classifier alone |
|---|---:|---:|---:|
| Correct topic when needed | 2/24 (8.3%) | 23/24 (95.8%) | 18/24 (75%) |
| No question when needed | 22/24 | 1/24 | 2/24 |
| Wrong topic when needed | 0/24 | 0/24 | 4/24 |
| False requests on clear prompts | 1/52 (1.9%) | 0/52 (0%) | 16/52 (30.8%) |
| Correct topic among all requests | 2/3 | 23/23 | 18/38 |
| Requests across all prompts | 3/76 (3.9%) | 23/76 (30.3%) | 38/76 (50%) |

Q6, “How many roots does z² + z + 2 have?”, was missed. The detector recognizes some root constructions but does not recognize “roots does” here. The intended question asks for the scalar domain. The discriminant is negative, so there are zero real roots and two complex roots. A context tag can be insufficient to settle the whole problem. For example graph questions can require loop conventions in addition to parallel-edge policy. One matching topic is not a guarantee of a complete or useful clarification.

### Simulated follow-up

The [follow-up script](../scripts/p25_followup.py) tried each offered context setting on the 19 correctly flagged prompts with a selectable field. Four other correctly flagged prompts require rephrasing. Q6 did not receive a question. The simulation kept the original wording unchanged. These 40 trials were run after scoring, without further training or parser edits.

* Six of 40 settings produced a formula, covering **3/19 prompts**. The outputs varied appropriately with the first sequence index (Q1), scope (Q18) and interval endpoints (Q19).
* 32/40 settings still produced unsupported syntax. For example, giving a logarithm base cannot add a logarithm operator to the grammar.
* Two settings for Q20 led the parser to repeat the endpoint question. Counting integers is unsupported. The UI advises rephrasing when an answer has already been supplied.

The main gap is translating the clarified input. A future study should measure correct completed translations per human minute and successful resolution after a question. No real human responses, correction rate or time savings are claimed.

## Classical classifier experiment

The local [classifier](../experiments/phase2_5/classifier.json) uses normalized character-trigram TF-IDF vectors and cosine similarity to normalized class centroids. It was fitted on the 50 prior clarification fixtures plus 24 earlier challenge prompts labeled clear. There are 46 topic examples and 28 clear examples. Training and scoring use the Python standard library. The classifier only sees text, ignores explicit context and cannot emit a mathematical AST. It suggested a topic for every unsupported control. Its high false-request rate makes it unsuitable as an automatic decision maker. It is an experimental comparator only. No neural training or paid service was used.

## Regression results

| Earlier material reused during development | Phase 2 | Phase 2.5 |
|---|---:|---:|
| Pilot prompts with references | 14/18 | 14/18 |
| Controlled Phase 1.5 prompts | 200/200 | 200/200 |
| Fixed-witness paraphrases | 0/25 | 25/25 |
| Previous challenge | 14/24 | 24/24 |
| Earlier clarification topics | 0/46 | 45/46 |

The earlier clarification labels include a choice about inclusive OR that conflicts with the current general convention. C38 did not trigger an exclusivity question. C49 prompted for a natural-number convention despite being labeled clear. All 1,280 prior synthetic rows were also checked in development. These are regression results rather than new evidence of generalization.

## Reproduction

Use Python 3.12+, pytest 8.4.2 and Lean 4.19.0 on PATH to include the older Lean tests. From the project root, use new output paths. Do not replace the release locks.

```powershell
python -X utf8 -m stage25 "A fixed integer b can be chosen so that every integer x is below b."
python -m scripts.phase25 development --output data/raw/repeat25/development
python -m scripts.phase25 fresh --output data/raw/repeat25/fresh
python -m scripts.p25_followup data/raw/repeat25/followup.csv
python -m pytest -q -ra
```

The suite passed **109 tests, zero failures and zero skips**. It checks the protected snapshots, release and classifier hashes, exact replay of fresh predictions excluding timing, scoring, syntax, UI requests, and simulated follow-up. The inspector was also checked in Chrome and the live local endpoint returned distinct quantifier orders for both scope choices. Keep future revisions separate from this locked experiment. This phase ends at typed mathematics, before Phase 3.
