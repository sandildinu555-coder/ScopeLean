"""Phase 2.5 adapter. Frozen Phase 2 files remain intact."""
from dataclasses import dataclass
import re

from stage1 import translate as original
from stage1.model import Issue, Result, build
from stage1.expressions import parse_predicate
from stage1.parser import TASKS, quantify
from .context import Context, QUESTIONS, ask, detect, issue_topic
from .language import normalize, sequence


@dataclass(frozen=True)
class Analysis(Result):
    topic: str = ""
    normalized: str = ""

    def json(self):
        return dict(super().json(), clarification_topic=self.topic, normalized_english=self.normalized)


def translate(statement: str, context=None) -> Analysis:
    ctx = context or Context()
    if not isinstance(ctx, Context):
        ctx = Context(**vars(ctx))
    text = " ".join(statement.split()).rstrip(".?")
    task = next((kind for lead, kind in TASKS if re.match(lead, text, re.I)),
                "decision" if statement.rstrip().endswith("?") else "proposition")
    if not text or len(statement)>1000:
        return Analysis(task, ctx, issue=Issue("unsupported_syntax","Enter one statement of up to 1,000 characters."))
    topic = detect(text, ctx)
    if topic:
        return Analysis(task, ctx, issue=ask(topic), topic=topic)
    try:
        seq = sequence(text, ctx)
        if seq:
            index, predicate = seq
            guards = [[">","n",index-1]] if index else []
            tree = quantify("all","n","Nat", guards, parse_predicate(predicate))
            return Analysis(task, ctx, ast=build(tree,ctx))
        rewritten = normalize(text, ctx)
        result = original(rewritten + ("?" if task=="decision" else ""), ctx)
        return Analysis(result.task,ctx,result.ast,result.issue,result.notes,issue_topic(result.issue),
                        rewritten if text != rewritten else "")
    except Issue as exc:
        topic = next((name for name, (_,_,question) in QUESTIONS.items()
                      if exc.question==question), issue_topic(exc))
        return Analysis(task,ctx,issue=exc,topic=topic)
    except RecursionError:
        return Analysis(task,ctx,issue=Issue("unsupported_syntax","The clauses are nested too deeply."))
