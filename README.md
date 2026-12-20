# ScopeLean

**When should a translator ask a mathematician for help?** This small, offline experiment turns controlled English into a symbolic statement and then a Lean 4 proposition. A reviewer can read the formula without knowing Lean.

Try “No term is zero.” Does the index start at 0 or 1? MathDB target O100800 excludes 0. A silent default could change the problem while still producing valid Lean.

## Try it

**Phase 2.5** · Double-click [Open-ScopeLean.cmd](Open-ScopeLean.cmd) on Windows or run
`python -m scripts.stage1_ui --open` from the repository root. The local inspector
accepts English and structured context and shows symbolic mathematics, a typed
tree, JSON and clarification questions. Stop the server with Ctrl+C in its terminal.

Use the engine selector to compare Phase 2 with Phase 2.5. Try **Choose witness scope**
and select each interpretation. The [Phase 2.5 report](docs/phase2_5.md) covers
the fresh evaluation, clarification follow-ups, limitations and reproducibility.

For Phase 2.5 JSON in a UTF-8 terminal, try
`python -X utf8 -m stage25 "The closed interval [5, 12] contains a rational number."`
For the frozen Phase 2 engine, try
`python -X utf8 -m stage1 "For each real x, there exists a real y such that y > x"`.
Read the [Phase 2 report](docs/phase2.md) for the grammar, measured performance,
failure cases and reproducibility instructions. The original pilot CLI below remains available.

[Open the second review](data/review_2/review.html) or read the [sampling and refinement notes](docs/review_2.md). The review edition preserves the original Phase 1.5 release.

See the [Phase 1.5 report](docs/phase1_5.md) for the expanded data, reproducible synthetic splits, validation commands and frozen reference set. The [Phase 1 report](docs/phase1.md) records the initial release and Windows setup. The original CLI still uses the pilot rules. The larger vocabulary is research data awaiting review.

Python 3.10+ with no dependencies. Use a UTF-8 terminal.

```sh
python scopelean.py "For each natural x, there exists a natural y such that y > x"
python scopelean.py --mode full "For all natural n != 0, a(n) != 0"
python scopelean.py --queue later.json "No term is zero." "For each natural n, a(n) <= 1"
python scopelean.py --resume later.json --queue remaining.json
python scopelean.py --mode auto --seq Int "Is a(n) bounded above?"
python scopelean.py --pilot
python scopelean.py --dataset
```

In the review session enter `For each natural n != 0, a(n) != 0` and then press `y` after checking the formula. Use a fresh queue filename each time. Input files for `--batch` are one statement per line. Each draft stands alone.

| Mode | On success | On uncertainty or unsupported syntax |
|---|---|---|
| auto | Emit draft | Abstain and log reason |
| selective (default) | Emit draft | Keep processing, optionally save review queue |
| full | Show formula and wait for approval or rewrite | Request rewrite or defer |

Auto and selective have the same parser. Their difference is the review workflow. Full review happens before Lean emission. No mode silently guesses missing information. A successful parse can still misinterpret intent.

## How it works

1. Recognize quantifier phrases, comparisons and a few sequence idioms. A tiny character bigram classifier fitted on hand-labelled IMO phrase counts suggests a quantifier for near-typos. Its suggestions cannot approve translations. The translator itself is rule-based.
2. Build ordered, typed binders, guards and a restricted predicate. Positive universal variables introduce an implication. Positive existential variables introduce a conjunction.
3. Render the formula or a Lean proposition. The sequence parameter defaults to Nat → Nat. Use --seq Int for Nat → Int. Naturals include zero. Use one binder per comma and single-letter variables. Name a is reserved.
4. During the audit, compare the generated function and reference by definitional equality using Lean's rfl. Normal translation does not call Lean.

## Development results

| Inputs | Drafts | Selective review | Lean reference matches |
|---|---:|---:|---:|
| Explicit controlled rewrites | 9/9 | 0/9 | 9/9 |
| Short paraphrases of the same targets | 4/9 | 5/9 | 4/4 emitted |
| Deliberate stress cases | 0/6 | 6/6 | No reference |

The first parser deferred all nine short prompts. Adding two context rules for trailing index conditions and integer bounds recovered four. The unresolved cases involve starting indices, a threshold question, infinite recurrence and fixed points. Some are parser limitations even when the English is clear. This is a **development set** tuned after inspection. The 18 prompts share nine targets from seven records. These numbers cannot estimate performance on new problems or the quality of human answers.

Three altered drafts dropped a nonzero condition, included an endpoint, or swapped quantifier order. All type-checked. All three failed rfl against their references. Failure of rfl alone does not establish inequivalence in general.

## Reproduce the comparison

Use Lean 4.19.0 on PATH. Only run the audit against a trusted checkout because it passes Lean source to the compiler.

```sh
git clone https://github.com/mathdb-lean/problems.git reference
git -C reference checkout 924bd70ab97fcf6f1eda41dac7ee1be7e0bc8bda
python scopelean.py --audit reference
```

The audit reads the actual target bodies from [MathDB's snapshot](https://github.com/mathdb-lean/problems/tree/924bd70ab97fcf6f1eda41dac7ee1be7e0bc8bda). It replaces sequence definitions with typed parameters, expands bounded existence and normalizes number type names. For O113019 only the predicate after the verdict biconditional is checked. This tests the logical structure in core Lean. No upstream project build, theorem proof, proof verification or extraction of sequence definitions is claimed.

The source questions come from [Formal Conjectures, OEIS](https://github.com/google-deepmind/formal-conjectures/tree/e04cc601840dd7a37f89b821a67f3a9e3c38d9c3/FormalConjectures/OEIS). Inputs are newly phrased for this pilot. The reference keys, queue reasons and outputs are available via --dataset.

To verify the phrase counts, check out [mathlib4](https://github.com/leanprover-community/mathlib4/tree/5318d0d18f53ecc81b2eb95f2ee316198d1e29e5/Archive/Imo) at that revision and append `--imo mathlib4/Archive/Imo` to the audit. The 2017–2026 filter found 12 files and 26 occurrences of seven phrases including comments. This sparse sample is not a decade of complete Olympiad papers. No large language model was trained.

## Next experiment

Freeze the grammar, reserve new sequence families, and compare direct translation with selective review. Measure incorrect accepted drafts, abstentions, review minutes and corrections separately. Ask whether the review queue can shrink without increasing silent mistakes.

Concept and supervision workflow proposed by Sandil Dinuwara. Prototype implementation, examples, tests and documentation developed with OpenAI Codex. Independent exploratory work, unaffiliated with MathDB or Caltech.
