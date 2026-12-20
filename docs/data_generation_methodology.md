# How generation and validation work

## From structure to text

The generator is an offline fixture builder. It does not parse user English. A prefix list has the operator first, followed by arguments. A binder has four fields giving quantifier, variable, domain and body. Variable leaves are strings and numerals are nonnegative integers. JSON is encoded inside quoted UTF-8 BOM CSV fields.

```json
["all","x","Real",["some","y","Real",[">","y","x"]]]
```

One actual realization is “For each real number x, there is at least one real number y such that y > x.” The corresponding expression is (∀ x : ℝ, (∃ y : ℝ, (y > x))). Here y can depend on x. Swapping the quantifiers requires one common witness.

1. Enumerate 32 predicate and quantifier patterns for each of Nat, Pos, Int, Rat and Real. Nat includes zero. Pos is a restricted natural binder. All uses an implication for positivity and some uses conjunction. A level 4 example may have both. Natural powers in the released generator are squares.
2. Check binder freshness, scope, arity, numeric sorts, function argument types and proposition positions. A numeral can be specialized by its peer. Mixed typed variables are rejected. No general coercion inference is attempted.
3. Canonicalize variables by binder position. Hash compact JSON using the first 16 hexadecimal SHA-256 digits to identify a typed structure. Replace domains with D before assigning the family hash. The 160 structures are 32 families instantiated in five domains. They do not represent 160 independent mathematical ideas. Similarities such as redundant positivity restrictions remain.
4. Sample without replacement from sorted identities using Python random.Random with seed 151. Realize eight controlled quantifier patterns per structure, alternating words and symbolic comparisons. The seed affects order and sampled subsets. All eight realizations share one split. The separate test wording adds one fixed-witness prompt per held-out structure.
5. Regenerate every released field and compare with CSV. Independently read the fully parenthesized Lean subset back to a prefix tree and compare with the expected lowered binders and guards. This catches changes such as replacing the existential conjunction by implication. It cannot detect all common design errors or establish English faithfulness.

| Level | Main English rows | Criterion |
|---|---:|---|
| 1 | 384 | Single unrestricted quantifier and one comparison |
| 2 | 320 | Two unrestricted binders and a relation |
| 3 | 496 | Single restricted binder, implication or compound predicate |
| 4 | 80 | Two positive natural binders with dependent scope and generated restrictions |
| 5 | 0 | Optional typed sequences ℕ → ℤ and functions ℤ → ℤ, tested separately and used in diagnostics |

Difficulty labels estimate structural complexity. They have no empirical difficulty calibration. Unsupported features include limits, general recursion, arbitrary function spaces, free parameters, division in generated formulas, coercions, general negation or uniqueness in the main English templates, and quantifier depths beyond two. Negation and uniqueness occur in diagnostic trees. Some prompts use mathematical notation within English, and some statements are false.

## Configuration

Run from the project root in Python 3.12. Use fresh output directories. Overwriting a prior experiment is intentionally rejected.

```powershell
python -m scripts.generate_mathematics data/raw/default
python -m scripts.generate_mathematics data/raw/small --count 6 --paraphrases 2 --depth 1 --domains Nat Int --operators all some "=" "<" "≥" --seed 1
python -m scripts.generate_mathematics data/raw/maps --count 12 --paraphrases 2 --domains Seq Func
python -m scripts.generate_mutations data/raw/default
```

The count is exact. The generator rejects an impossible request instead of padding duplicates. For example the test requesting 9,999 structures from the default pool raises a capacity error. A sequence indexed by an integer variable also fails type validation. During development, “for all rational number x” was replaced with a grammatical singular construction before freezing. The generator checks do not independently verify the revised English.

## Mutation semantics

Each named edit acts on a closed parent tree. Eight constants from 7 through 14 exercise each of 15 rules. Reusing parents across edit types gives 96 distinct parent IDs and 120 pairs. These are variations of 15 mechanisms. All stay in the diagnostic split. The full [mutation file](../data/mutations.csv) contains both trees, mathematics, Lean and evidence. The 15 M7 rows in semantic_errors.csv provide English and review prompts for a subset of these same pairs. Count them only once.

For the uniqueness rule, the parent claims exactly one positive natural at most k. Both 1 and 2 qualify for every selected k, so existence holds and uniqueness fails. These eight labels use an explicit argument. The other 112 pairs are structurally different with unresolved semantic relationship. For instance, changing a strict bound to a weak one may leave a closed universal statement false on both sides. The dependency edit intentionally leaves one unused binder. Its warning is useful evidence for a future detector.
