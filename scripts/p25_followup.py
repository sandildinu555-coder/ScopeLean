"""Post-evaluation diagnostic. Simulated answers are neither labels nor human feedback."""
from collections import Counter
import argparse
from pathlib import Path

from scripts.phase25 import OUT, load, version, verify_previous, SCHEMAS, write, require
from stage25 import Context, translate
from stage25.context import OPTIONS

SCHEMAS["followup25"] = "id english topic answer status math remaining_issue"
CHOICES = {**OPTIONS, "natural_start":(0,1), "sequence_start":(0,1),
           "default_domain":("Real","Rat")}


def trials():
    verify_previous()
    require(load(OUT/"freeze.json")["files"]==version(),"Engine drift")
    prompts = load(OUT/"fresh_inputs.json")
    answers = load(OUT/"fresh_gold.json")
    rows = []
    for p,g in zip(prompts,answers,strict=True):
        if g["group"]!="needs_context":
            continue
        result = translate(p["text"],Context(**p["context"]))
        require(result.topic == g["topic"] or not result.topic,"Wrong question")
        if not result.topic:
            continue
        for value in CHOICES.get(result.topic, ()):
            ctx = Context(**{**p["context"], result.topic:value})
            next_result = translate(p["text"],ctx).json()
            rows.append(dict(id=p["id"], english=p["text"], topic=result.topic,answer=value,
                             status=next_result["status"], math=next_result["mathematics"] or "",
                             remaining_issue=next_result["reason"] or ""))
    return rows


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output",type=Path)
    rows=trials()
    write(parser.parse_args().output,"followup25",rows)
    print(Counter(r["status"] for r in rows),len({r["id"] for r in rows}))
