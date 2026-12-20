"""Prediction only. Run in a temporary directory containing the two engines."""
import json
import statistics
import sys
import time

import scopelean
from stage1 import Context, translate


def legacy(text, ctx):
    try:
        tree = scopelean.parse(text, ctx.sequence_domain or "Nat")
        return tree, tree.render()
    except scopelean.Review as e:
        return None, str(e)


def current(text, ctx):
    result = translate(text, ctx)
    return result, result.ast.symbol() if result.ast else result.issue.reason


def measure(items, repeats=11):
    output = []
    engines = [legacy, current]
    for i, (text, settings) in enumerate(items):
        ctx = Context(**settings)
        for fn in engines[::1 if i % 2 else -1]:
            result, message = fn(text, ctx)
            samples = []
            for _ in range(repeats):
                start = time.perf_counter_ns()
                fn(text, ctx)
                samples.append(time.perf_counter_ns() - start)
            if fn is legacy:
                accepted = result is not None
                status = "translated" if accepted else "review"
                tree = None
                kind = "" if accepted else "legacy_review"
                question = message if not accepted and "?" in message else ""
                task = ""
            else:
                accepted = result.ast is not None
                question = result.issue.question if result.issue else None
                tree = result.ast.prefix() if accepted else None
                kind = result.issue.kind if result.issue else ""
                task = result.task
                status = "translated" if accepted else "clarify" if question else "unsupported"
            output.append(dict(position=i, engine=fn.__name__, status=status,
                               text=text, context=settings, task=task, category=kind,
                               question=question or "", math=message if accepted else "",
                               reason="" if accepted else message, tree=tree,
                               median_ns=statistics.median(samples)))
    return output


if __name__ == "__main__":
    print(json.dumps(measure(json.load(sys.stdin))))
