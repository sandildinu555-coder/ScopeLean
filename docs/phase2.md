# ScopeLean Phase 2 · English to typed mathematics

**The new engine matched 14 of 18 reference-bearing development prompts, compared with 13 for the pilot.** It matched 200/200 controlled test prompts and 0/25 additional phrasings of those same structures. A separate challenge with 12 new mathematical structures produced 14/24 matches. The main limitation is sensitivity to wording. The clarification probe also shows that the engine often abstains without identifying what information a user could supply.

This is a local, AI-assisted experiment. No neural training, Lean generation for new predictions, human intervention study or independent human verification was performed. The old translator, data and frozen releases are unchanged.

## Try the inspector

On Windows double-click [Open-ScopeLean.cmd](../Open-ScopeLean.cmd) or run `python -m scripts.stage1_ui --open` from the project root with Python 3.12 or newer. The server binds only to 127.0.0.1, prints a local URL and keeps no statement history. Close the terminal or press Ctrl+C to stop a foreground session. Only use the printed address. The server serves three fixed assets and a JSON translation endpoint. No arbitrary file browsing or code execution is required.

1. Select **Dependent witness**. The tree shows that y may depend on x. Switch to JSON to inspect the type of each occurrence.
2. Select **Missing sequence index**. The context gives integer values but leaves the index open. Choose n = 1 and inspect again. The result restricts n to positive indices. Try n = 0 to see the difference.
3. Select **False claim**. The literal implication stays visible alongside a counterexample and an optional simplification. Absence of a warning does not establish truth.
4. Compare **Find a witness**, **Find all solutions** and **Proof request**. The output specifies the mathematical task. No solution or proof is attempted.

The UI takes structured context through four fields. Empty fields remain unspecified. Context is per request, with no reuse between sources. The same analysis is available as JSON.

```powershell
python -X utf8 -m stage1 "For each real x, there exists a real y such that y > x"
python -X utf8 -m stage1 "No term is zero." --sequence-domain Int --sequence-start 1
python -X utf8 -m stage1 "For every number t, t + 1 > t" --default-domain Rat
python -X utf8 -m stage1 "For every natural x, x² > 0" --natural-start 0
```

## What Stage 1 implements

[Parser](../stage1/parser.py) · [Expression grammar](../stage1/expressions.py) · [Typed tree](../stage1/model.py) · [Optional diagnostics](../stage1/inspect_math.py)

The parser classifies the request, recognizes selected implicit forms, then peels off ordered binders. Arithmetic is grouped before comparisons, which are grouped before logical connectives. A typed construction pass resolves names in scope, assigns types to numerals, checks sequence indices and rejects cross-domain operations lacking an explicit interpretation. A positive universal introduces an implication and a positive existential introduces conjunction. Restrictions are retained. The parser supports Nat, Int, Rat and Real, sign restrictions, unique existence, addition, multiplication, nonnegative numeral powers, negation, inequalities, implication, equivalence and inclusive or explicitly exclusive disjunction.

A witness carries the ordered list of in-scope universal variables under permitted_dependencies. This describes what can be used to choose it. It does not establish that a constant witness is impossible. For example, in ∀ x ∈ ℕ, ∃ y ∈ ℕ, y ≤ x, both y = x and the constant zero work. Sequence a is an external context parameter. Its applications record a natural input and their result type.

A proposition, request for a proof, decision question, request for a witness and request for all solutions have distinct task tags. Solution sets are represented by set comprehension. Definition requests are classified but unsupported. Some compressed English is accepted, such as “The square of a real number is nonnegative,” “The integers have no greatest element,” and “The open interval (1,4) contains a rational number.” This is a hand-written grammar. It does not blindly substitute the full vocabulary CSV. Its limitations include one-letter variables, restricted binder order, selected sequence idioms, no general division, general functions, implicit coercion search, discourse resolution or arbitrary definitions. Parenthesize mixed connectives.

Context can determine a missing domain, the meaning of natural numbers, the sequence value type and its first index. Bare natural binders can request a convention. Explicit zero annotations conflicting with context trigger clarification. For legacy bounded-sequence idioms the parser can fall back to the natural convention when no sequence start is given. Unqualified “No term is zero” requires its own index choice. Domain labels in the AST are the ambient types, so restrictions appear in the body. Symbolic ℕ denotes the ambient zero-based type.

The optional diagnostic pass probes a small set of integer inputs for single universal statements. It only reports actual counterexamples within that subset. It also displays two conservative simplifications for repeated conditions and natural nonnegativity. The Phase 1.5 eight equivalence checks remain a separate fixture test. No general mathematical decision procedure is claimed.

## Evaluation design

The [original script](../scopelean.py) ran through its existing parse and symbolic rendering methods. Stage 1 ran through translate and symbolic rendering. No model loaded dataset answers. Both received the same English. On pilot rows the pilot receives its original sequence codomain. The new engine receives that codomain and the pilot's natural convention of zero included. The sequence start itself is left open. The prototype has no interface for additional scalar context. This is a comparison of implemented systems, not an ablation isolating the contribution of ASTs.

1. Run the original 24 examples. The 18 reference-bearing prompts are nine controlled rewrites plus nine related short forms. They cover nine abstract targets from seven problem numbers. Six stress prompts have no gold formulas. Those affect coverage and routing only.
2. Freeze the [engine, worker and scorer hashes](../experiments/phase2/freeze.json) after development. The pilot, earlier reviews and synthetic training examples were available during development. The engine was not tuned after the held-out runs.
3. Evaluate the frozen Phase 1.5 test set and the 25 additional wordings separately. Ten of 25 typed structures appeared in the first two review samples. The other 15 account for 120 main prompts, of which Stage 1 matched 120/120 and the prototype matched 6/120. The common grammar and test design were already known. These are held out from fitting, with prior visibility during curation.
4. After the engine freeze, author and lock [24 additional prompts](../experiments/phase2/challenge_inputs.json) with [12 paired target trees](../experiments/phase2/challenge_gold.json) before running either engine on them. No exact canonical target matches any of the 160 earlier generated structures. These AI-authored pairs were selected to stress related wordings. They are neither a random sample nor independently authored by mathematicians. The same author knew the grammar. No claims of external generalization are warranted.
5. Use the original 50 clarification cases as a supplemental routing diagnostic. No answers or source-context conventions were provided. The 30 separate MathDB declaration targets still lack independently sourced English, so they do not contribute to any reported accuracy.

The [worker](../scripts/phase2_worker.py) runs under isolated Python in a temporary working directory containing copies of the two engines and worker. Only text and context are passed over stdin. There are no references in that directory. This is data separation, not an OS security sandbox. The [runner](../scripts/phase2_benchmark.py) writes predictions and their SHA-256 before opening target tables for scoring. Integrity checks access file bytes for hashes outside the worker. The pilot input CSV itself contains historical draft fields which are never passed to inference.

## Results

**Accuracy** below means whole-statement normalized structural matches divided by inputs with references, including abstentions. **Coverage** means automatically emitted outputs divided by all inputs. **Questions** counts actual question strings generated by Stage 1 and legacy review reasons containing a question mark. It is a routing proxy, not a count of completed human interactions. **Review** includes all legacy review routes and only explicit Stage 1 clarification routes. Stage 1 separately records unsupported syntax. Times are mean microseconds per prompt.

| Set | Engine | Accuracy | Coverage | Questions | Review | Unsupported separately | Mean µs |
|---|---|---:|---:|---:|---:|---:|---:|
| Development | Pilot | 13/18 (72.2%) | 13/24 (54.2%) | 10/24 (41.7%) | 11/24 (45.8%) | — | 137.00 |
| Development | Stage 1 | 14/18 (77.8%) | 14/24 (58.3%) | 8/24 (33.3%) | 8/24 (33.3%) | 2/24 | 161.79 |
| Controlled holdout | Pilot | 10/200 (5%) | 10/200 (5%) | 140/200 (70%) | 190/200 (95%) | — | 856.60 |
| Controlled holdout | Stage 1 | 200/200 (100%) | 200/200 (100%) | 0/200 (0%) | 0/200 (0%) | 0/200 | 399.93 |
| Extra wordings | Pilot | 0/25 (0%) | 0/25 (0%) | 25/25 (100%) | 25/25 (100%) | — | 169.32 |
| Extra wordings | Stage 1 | 0/25 (0%) | 0/25 (0%) | 0/25 (0%) | 0/25 (0%) | 25/25 | 1,139.46 |
| New challenge | Pilot | 5/24 (20.8%) | 5/24 (20.8%) | 14/24 (58.3%) | 19/24 (79.2%) | — | 355.43 |
| New challenge | Stage 1 | 14/24 (58.3%) | 14/24 (58.3%) | 1/24 (4.2%) | 1/24 (4.2%) | 9/24 | 462.13 |

The combined frozen set gives 10/225 (4.4%) pilot matches and 200/225 (88.9%) Stage 1 matches. Those 225 prompts share only 25 structures. For the new challenge, both wordings matched in 2/12 families for Stage 1 and 0/12 for the pilot. The other ten Stage 1 families had just one success each. Do not treat paraphrases as independent trials. With only five domain-independent controlled test families and a hand-selected challenge, population confidence intervals would be misleading.

### Preservation and semantic errors

The scorer alpha-renames binders, expands positive domains and normalizes reversed comparisons such as x > 2 and 2 < x. It compares ordered quantifier kinds, ordered ambient binder domains and the full predicate including operators, restrictions and variable references. The pilot reader handles the restricted MathDB target bodies, abstracts the sequence and discards the verdict side of O113019 as in the original audit. The supplied sequence type is shared context rather than a predicted binder. Scores concern mathematical content. Task classification and proof correctness are outside these metrics.

| Set | Engine | Quantifiers preserved | Domains preserved | Full matches among scored emissions | Observed mismatches |
|---|---|---:|---:|---:|---:|
| Development | Pilot | 13/13 | 13/13 | 13/13 | 0/13 |
| Development | Stage 1 | 14/14 | 14/14 | 14/14 | 0/14 |
| Controlled holdout | Pilot | 10/10 | 10/10 | 10/10 | 0/10 |
| Controlled holdout | Stage 1 | 200/200 | 200/200 | 200/200 | 0/200 |
| Extra wordings | Both | undefined | undefined | no emissions | undefined |
| New challenge | Pilot | 5/5 | 5/5 | 5/5 | 0/5 |
| New challenge | Stage 1 | 14/14 | 14/14 | 14/14 | 0/14 |

Every scored emission matched the supplied tree under these rules. No observed mismatch is evidence only about those outputs. An unresolved structural difference would be labeled inconclusive, never automatically a verified mathematical error. Neither human semantic accuracy nor absence of all silent errors has been established. Missing translations are a significant failure mode.

### Timing

Windows, portable CPython 3.12.10, one process per prediction set. Each prompt has one untimed call per engine followed by 11 measured calls, alternating engine order by row. Measurements use perf_counter_ns. The table averages per-prompt medians. Median-of-medians for pilot versus Stage 1 was 121.70 vs 157.70 µs on development, 237.85 vs 395.35 µs on main held-out prompts, 198.10 vs 906.60 µs on extra wordings and 187.55 vs 461.35 µs on challenge prompts. The controlled pilot mean is sensitive to expensive fallback cases. Startup, imports, UI, optional JSON diagnostics, file I/O, scoring and human time are excluded. There is no consistent speed advantage.

## Successes and failures

* **P10** “Can a(n) be positive for some n above 250000?” produced ∃ n ∈ ℕ, n > 250000 ∧ a(n) > 0. The pilot could not move the trailing existential into scope. This accounts for the one added development match. Both engines matched 9/9 controlled inputs. Short matches were 4/9 and 5/9.
* **Challenge C4** “There is an integer strictly between six and nine” produces a single witness with two strict bounds. **C13 and C14** map “only if” and “necessary for” to the same implication. **C21** binds two inputs before a common witness. **C23** preserves explicit exclusive or.
* **P04, P08 and P16** need an index convention or intended value range. **P18** needs the intended force of “only.” **P19–P21** lack a domain or binder or reuse a bound name. **P24** has a misspelled quantifier. **P22** introduces unsupported distinctness and mixed types. **P23** uses a trailing binder interrupted by “works for.” The latter two are unsupported by Stage 1 and require rephrasing. These are development controls, not evidence that all such English is ambiguous.
* **All 25 extra prompts** use a construction like “A single real number x can be fixed so that each real number y is strictly below x.” The grammar expects the existential lead before its domain. Its unsupported-arithmetic fallback is misleading here. No answer was emitted. On the main holdout the legacy failures consisted of 80 domain messages, 50 binder-format failures, 40 spelling/binder heuristics and 20 dependency warnings.
* **Challenge failures** C2 is an implicit shared subject. The question about an unused variable is unhelpful. C6 requires interpreting “two greater than it.” C8 omits the second subject. C10 nests a sign restriction inside a square phrase. C12 describes an upper bound indirectly. C16 puts uniqueness after an equation. C18 puts the sequence threshold first. C20 uses “doubling” and “never smaller.” C22 describes a pair and a common bound through nouns. C24 uses “exactly one” for disjunction rather than unique existence.

The [failure ledger](../experiments/phase2/diagnostics/failures.csv) lists all 290 non-emissions across both engines and the three main runs, with English, engine message, question and diagnosis. It includes appropriate deferrals and unscored stress inputs.

### Clarification diagnostic

Of 36 missing-context and 10 ambiguity cases, Stage 1 asked 1/46 (2.2%) questions and returned unsupported on 45/46. Its single question, on clarification C40, asked about grouping instead of whether both choices are allowed. The pilot sent all 46 to review and 44/46 messages contained a question. Many requests were generic. On four clear but originally unsupported controls, the pilot requested review on all four. Stage 1 translated C47 and returned unsupported on three. Some older OR examples use a different ambiguity policy than the current inclusive default. These labels measure routing against the earlier fixtures and do not measure correction usefulness.

The missing-context groups include sequence naming, counting, scalar fields, angle units, logarithm bases, monotonicity, graph conventions and restrictions on inversion. Most never reach the context checks because their syntax is not recognized. Scope and mixed-logic cases likewise need richer construction detection. Lower referral rates do not establish better selective supervision. No genuine human response, clarification efficiency or human review time was measured.

## Reproduction and files

[Development rows](../experiments/phase2/development/results.csv) · [Held-out rows](../experiments/phase2/heldout/results.csv) · [Challenge rows](../experiments/phase2/challenge/results.csv) · [Clarification metrics](../experiments/phase2/diagnostics/clarification_metrics.json)

Each main folder also contains metrics.json, predictions.json and run.json. Use Python 3.12 with pytest 8.4.2 and Lean 4.19.0 on PATH for all original checks. The inspector uses only the standard library. From the repository root choose fresh paths for repeat runs.

```powershell
python -m pytest -q -ra
python -m scripts.validate
python -m scripts.check_data_leakage
python -m scripts.phase2_benchmark development --output data/raw/p2-repeat/dev
python -m scripts.phase2_benchmark heldout --output data/raw/p2-repeat/heldout
python -m scripts.phase2_benchmark challenge --output data/raw/p2-repeat/challenge
python -m scripts.phase2_diagnostics data/raw/p2-repeat/diagnostics --rerun
```

The held-out runner verifies the saved engine hashes. It refuses to overwrite existing runs. Do not replace the freeze file to accommodate a new revision. The original development invocation used the default folder followed by the freeze subcommand. The new challenge inputs and gold answers were locked separately. The supplemental diagnostics script reads the original failure logs to reproduce its ledger and can rerun the routing probe. Exact durations vary.

**Validation** · 72 tests passed, no failures or skips. This includes 43 earlier tests, the new grammar and task checks, HTTP context round trips, reference access rejection, hash checks and score reproduction. The original pilot, pinned imports, leakage checks, 13 abstracted Lean comparisons, three negative controls and 12-file phrase audit reproduced. The local inspector rendered in Chrome using the installed Python 3.14.5 interpreter. Legacy Lean checks are separate from this Stage 1 evaluation.

**Review decision** · Before Phase 3, prioritize independent English annotation, better fixed-witness and implicit syntax, and a clarification detector that can recognize missing conventions before a full parse. Any subsequent experiment needs fresh holdouts. This release stops at symbolic mathematics.
