"""Read only statements, context and a small lexical classifier. No reference access."""
import json
import math
from collections import Counter, defaultdict
from statistics import median
import sys
from time import perf_counter_ns

import stage1
import stage25
from stage25.context import issue_topic


def features(text):
    text = " " + text.casefold() + " "
    return Counter(text[i:i+3] for i in range(len(text)-2))


def unit(weights):
    norm = math.sqrt(sum(x*x for x in weights.values())) or 1
    return {k: v/norm for k,v in weights.items()}


def vector(text, idf):
    return unit({t:n*idf[t] for t,n in features(text).items() if t in idf})


def fit(pairs):
    """Character trigram TF-IDF centroids, one normalized vector per topic."""
    counts = Counter(t for text,_ in pairs for t in features(text))
    idf = {t:1+math.log((1+len(pairs))/(1+n)) for t,n in counts.items()}
    centers = defaultdict(Counter)
    for text,key in pairs:
        centers[key].update(vector(text, idf))
    return dict(idf=idf, centers={k:unit(v) for k,v in centers.items()})


def classify(text, model):
    query = vector(text, model["idf"])
    scores = [(sum(n*center.get(t,0) for t,n in query.items()), label)
              for label,center in model["centers"].items()]
    score, label = max(scores)
    return label if score > 0 else "clear"


def run(items, model):
    rows = []
    for i, (text, settings) in enumerate(items):
        lexical = classify(text,model)
        for engine in ((stage1,stage25) if i%2 else (stage25,stage1)):
            ctx = engine.Context(**{k:v for k,v in settings.items() if k in engine.Context.__dataclass_fields__})
            times = []
            for _ in range(8):
                start = perf_counter_ns()
                r = engine.translate(text,ctx)
                math_text = r.ast.symbol() if r.ast else None
                times.append(perf_counter_ns()-start)
            topic = getattr(r, "topic", None) or issue_topic(r.issue)
            rows.append(dict(position=i,engine=engine.__name__,task=r.task,math=math_text or "",
                             tree=r.ast.prefix() if r.ast else None,
                             topic=topic or "clear", lexical=lexical, median_ns=median(times[1:]),
                             reason=r.issue.reason if r.issue else "",
                             question=(r.issue.question or "") if r.issue else "",
                             status="translated" if r.ast else "clarify" if r.issue.question else "unsupported"))
    return rows


if __name__ == "__main__":
    print(json.dumps(run(json.load(sys.stdin),json.load(open("classifier.json",encoding="utf-8")))))
