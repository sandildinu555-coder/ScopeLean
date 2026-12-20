# Phase 1.5 · Second review

[Interactive sheet](../data/review_2/review.html) · [CSV sample](../data/review_2/review_sample_2.csv) · [First review](review28.html)

Open the HTML file locally. Judge whether the refined English and its stated context agree with the original formula and Lean expression. The mathematical assessment starts collapsed. A false statement can still deserve “Faithful.” Use **Export decisions** before closing and **Resume JSON** to continue. The page stores no permanent edits. Keep exports separate from the frozen records. Decisions and notes start blank.

## What changed

These files form a review edition. The frozen release, its hash lock, the original sample and the translator remain unchanged. Both new and original wording are available for side-by-side inspection. All new annotations are AI-assisted and awaiting review. No item is marked human-approved.

* [Wording](../data/review_2/wording.csv) joins to the frozen synthetic table by record_id. It covers all 1,280 rows, of which 448 have wording or context edits. The 200 fixed-witness statements put the universal phrase before the predicate. The 256 natural-domain rows state the zero convention once in context. The 40 disjunction rows explicitly permit both conditions. Counts overlap. Read context together with the English.
* [Mathematical notes](../data/review_2/mathematical_notes.csv) join by the record ID before the hyphen. Each of 160 structures has a separate truth assessment and argument. The 68 assessed false have warnings. The other 92 were assessed true. Integer substitutions supply witnesses and counterexamples where sufficient. Remaining cases use arguments specific to this grammar. These assessments are separate from translation scores and compiler status.
* Eight structures, covering 64 wordings, have redundant premises. Their exact original ASTs, mathematical statements and Lean propositions remain authoritative. Separate fields contain optional simplified trees and expressions. Lean 4.19.0 proved all eight biconditionals. An equivalence proof does not prove either proposition true. See rows 1 and 6 of this sample.
* [Connective diagnostics](../data/review_2/connective_cases.csv) contain four cases in each of five domains. The gap predicate x < 2 or x > 4 rejects 2, 3 and 4. The overlapping predicates x > 1 and x < 4 distinguish inclusive or, exclusive or and conjunction. At x = 2 both conditions hold, so exclusive or fails. At x = 1 only the second holds, so conjunction fails. Probe columns describe predicate values on 1 through 5, not complete solution sets. All 20 trees passed structural checks. Lean elaborated the 12 Nat, Pos and Int declarations. The eight Rat and Real declarations still require a suitable environment.

## Sample design and limitations

Seed 152 selects 32 distinct typed structures after excluding all 28 first-round structures. Each of the eight original outer template indices contributes two universal and two existential prompts. The sample covers all 28 populated split × difficulty × domain cells, plus four focus slots for repeated positivity, automatic natural nonnegativity, inclusive disjunction and another existential opening. Within eligible groups the sampler prefers less represented families and breaks ties with seeded shuffling. This balances coverage rather than estimating how frequently issues occur.

The sample includes 17 training, 10 validation and 5 test records. Twenty original expressions have a successful Phase 1.5 Lean elaboration record. Twelve real or rational expressions have no such check. Ten claims were assessed false and 22 true. All are review examples. Neither their annotations nor the new diagnostic cases belong in a model's training input. The source test split has now been inspected for curation. Keep a separate untouched benchmark for independent performance claims.

## Reproduce

Run from the repository root in Python 3.12 with Lean 4.19.0 on PATH. The generator checks the frozen source hashes and requires a new output directory.

```powershell
python -m scripts.refine_review data/raw/review2-repeat
python -m scripts.check_refinements
python -m pytest -q -ra
```

The full suite passed 43 tests with zero failures and zero skips, including reproducibility, original source integrity, sample coverage and Lean checks. A separate JavaScript smoke test with simulated page controls checked navigation, note retention, export and resume. Browser rendering was not visually tested. No Phase 2 implementation or training was performed.
