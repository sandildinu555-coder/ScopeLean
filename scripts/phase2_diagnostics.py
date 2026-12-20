"""Reproduce the supplementary clarification probe and the failure ledger."""
from collections import Counter
from pathlib import Path
import argparse
import json
from scripts.phase2_benchmark import DATA, OUT, SCHEMAS, predict, read, revision, store, write
from scripts.validate import require

SCHEMAS["failure_ledger"] = ("evaluation record_id engine english outcome parser_reason "
                             "question diagnosis")
PILOT = {
    "P04":"The first sequence index is unknown. Zero changes the target.",
    "P08":"The positive values are specified but the allowed witness indices are not.",
    "P10":"The legacy grammar misses the trailing existential and the word above.",
    "P16":"The sequence type does not establish what ‘every number’ ranges over.",
    "P18":"Only can restrict all fixed points or additionally assert both listed points are fixed.",
    "P19":"No scalar domain was supplied for number.",
    "P20":"The variable y has no binder.",
    "P21":"The grammar rejects shadowing of x to avoid changing its scope.",
    "P22":"Distinctness lacks a clear comparison object and an explicit type conversion.",
    "P23":"The binder is interrupted by works for. The legacy system asks about dependency.",
    "P24":"A misspelled quantifier requires confirmation.",
}
CHALLENGE = {
    "C2":"The postmodifier above six and must exceed require a shared implicit subject. The new unused-variable question is misleading.",
    "C4":"Implicit witnesses and verbal interval expressions are outside the legacy parser.",
    "C5":"The original comparison grammar has no addition.",
    "C6":"A relative witness two greater than it requires pronoun resolution and an offset.",
    "C8":"The two branches share a subject and copula. The second predicate omits both.",
    "C9":"The legacy grammar lacks reals, initial if clauses and powers.",
    "C10":"Negative real is nested inside the square phrase. The implicit rewrite expects a plain domain.",
    "C11":"Rational domains and arithmetic exceed the baseline grammar.",
    "C12":"A fronted indefinite and bounds from above require a uniform bound construction.",
    "C13":"The original parser lacks only if.",
    "C14":"The original parser lacks necessary for and its reversed clause order.",
    "C15":"Legacy defers explicit uniqueness.",
    "C16":"Uniqueness follows an equation and requires extracting the unknown and domain from separate clauses.",
    "C18":"Index nine or higher is an inclusive threshold expressed before an unnamed term.",
    "C19":"The baseline cannot consume a default scalar context or parse addition.",
    "C20":"Doubling and never smaller require an implicit binder and a comparative paraphrase.",
    "C22":"Pair of integers implies two binders and a common bound implies two inequalities.",
    "C23":"The original parser does not support explicit exclusive disjunction.",
    "C24":"Exactly one of two conditions expresses exclusive disjunction, not witness uniqueness.",
}


def explain(name, row):
    if name == "development":
        return PILOT[row["record_id"]]
    if name == "challenge":
        return CHALLENGE[row["record_id"]]
    if row["group"] == "paraphrases":
        return ("The fixed-witness construction uses can be fixed so that. Neither grammar "
                "extracts this fronted indefinite binder. Arithmetic is a misleading fallback message.")
    reason = row["reason"]
    if reason.startswith("Which domain"):
        return "The legacy grammar cannot resolve this domain phrase."
    if reason.startswith("Is the witness"):
        return "A trailing universal triggered the prototype's dependency heuristic."
    if reason.startswith("Check the binder"):
        return "An unfamiliar binder is treated as a potential spelling error."
    return "A quantifier or typed binder does not fit the prototype's comma grammar."


def main(folder: Path, rerun: bool):
    require(revision() == json.loads((OUT/"freeze.json").read_text())["files"], "Engine drift")
    folder.mkdir(parents=True,exist_ok=False)
    cases = read(DATA/"clarifications.csv","clarifications")
    if rerun:
        preds = predict([(r["original_statement"],{}) for r in cases])
        store(folder/"clarification_predictions.json",preds)
    else:
        preds = json.loads((OUT/"clarification_predictions.json").read_text(encoding="utf-8"))
    summary = {}
    for group in ("missing_context","ambiguity","unsupported_syntax"):
        summary[group] = {}
        for engine in ("legacy","current"):
            subset = [p for p in preds if p["engine"]==engine and
                      cases[p["position"]]["ambiguity_type"]==group]
            summary[group][engine] = dict(total=len(subset),statuses=Counter(p["status"] for p in subset),
                                          questions=sum(bool(p["question"]) for p in subset))
    store(folder/"clarification_metrics.json",summary)
    failures = []
    for name in ("development","heldout","challenge"):
        rows = read(OUT/name/"results.csv","measurements")
        for row in rows:
            if row["math"]:
                continue
            failures.append(dict(evaluation=name,record_id=row["record_id"],engine=row["engine"],
                                 english=row["text"],outcome=row["status"],parser_reason=row["reason"],
                                 question=row["question"],diagnosis=explain(name,row)))
    write(folder/"failures.csv","failure_ledger",failures)
    print(len(failures), "non-emissions across both engines")


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("folder",type=Path)
    parser.add_argument("--rerun",action="store_true")
    args=parser.parse_args()
    main(args.folder,args.rerun)
