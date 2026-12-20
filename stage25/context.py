"""Context checks that can run even when the predicate grammar cannot parse a sentence."""
from dataclasses import dataclass
import re

from stage1.model import Context as BaseContext, Issue

OPTIONS = {
    "angle_unit": ("degrees", "radians"),
    "log_base": ("e", "2", "10"),
    "increasing": ("strict", "weak"),
    "parallel_edges": ("allowed", "forbidden"),
    "division": ("partial", "total"),
    "dependency": ("uniform", "per_input"),
    "endpoints": ("open", "closed"),
}


@dataclass(frozen=True)
class Context(BaseContext):
    angle_unit: str | None = None
    log_base: str | None = None
    increasing: str | None = None
    parallel_edges: str | None = None
    division: str | None = None
    dependency: str | None = None
    endpoints: str | None = None

    def __post_init__(self):
        super().__post_init__()
        for name, options in OPTIONS.items():
            if getattr(self, name) not in (*options, None):
                raise ValueError(f"Invalid {name}")


QUESTIONS = {
    "sequence_start": ("missing_context", "Sequence index convention missing.",
                       "Does the sequence begin at index 0 or index 1?"),
    "sequence_domain": ("missing_context", "The sequence type is unknown.",
                        "What type of values does the sequence take?"),
    "natural_start": ("missing_context", "Natural-number convention missing.",
                      "Does this source include zero among the natural numbers?"),
    "default_domain": ("missing_context", "No scalar domain is specified.",
                       "Which domain applies to the unknowns, for example real or complex numbers?"),
    "angle_unit": ("missing_context", "The angle has no unit.",
                   "Are the numerical angles in degrees or radians?"),
    "log_base": ("missing_context", "The logarithm base is unspecified.",
                 "Which logarithm base should be used here?"),
    "increasing": ("missing_context", "Increasing can allow or exclude ties.",
                   "Does increasing mean strictly increasing or nondecreasing?"),
    "parallel_edges": ("missing_context", "The graph convention affects edge counts.",
                       "Can parallel edges connect the same pair of vertices?"),
    "division": ("missing_context", "A denominator might be zero.",
                 "Is zero excluded from the denominator's domain, or is inversion defined at zero?"),
    "dependency": ("ambiguity", "Two witness scopes are plausible.",
                   "Can the choice depend on each input, or must one fixed choice work for all inputs?"),
    "endpoints": ("ambiguity", "The interval endpoints are unspecified.",
                  "Are the endpoints excluded or included? For a half-open interval give explicit inequalities."),
    "grouping": ("ambiguity", "The arithmetic grouping is unclear.",
                 "Does the multiplier apply to the entire sum or just its first term?"),
    "negation": ("ambiguity", "Negation may apply to the quantifier or its predicate.",
                 "Do you mean none satisfy the condition, or only that not all satisfy it?"),
    "alternatives": ("ambiguity", "The selection instruction leaves the number of choices unclear.",
                     "May both alternatives be selected, or must exactly one be chosen?"),
}


def ask(topic):
    return Issue(*QUESTIONS[topic])


def detect(text, ctx):
    """Return one actionable issue at a time. A missing grammar rule alone is not ambiguity."""
    s = text.casefold().strip(" .?!")
    def has(pattern):
        return re.search(pattern, s) is not None

    if has(r"^(?:all|every)\b.*\b(?:are|is|do|does) not\b") and not has(
            r"\b(?:not equal|not less|not greater|not negative|not exceed)\b"):
        return "negation"
    if has(r"\b(?:twice|double|three times|triple) (?:a number|the number|[a-z]) (?:plus|minus)\b"):
        return "grouping"
    if not ctx.dependency and has(r"^(?:a|an|some) (?!single |fixed |common |same ).+ (?:for|to|divides|serves) (?:each|every|all)\b") and not has(
            r"\b(?:such that|can be fixed|can be chosen so that|independent of|is shared)\b"):
        return "dependency"
    if not ctx.endpoints and has(r"\bbetween\b") and not has(
            r"(?:strictly between|inclusiv|exclusiv|endpoints?|between (?:two |the )?vertices|edges?|distance between)"):
        return "endpoints"
    if not ctx.angle_unit and has(r"\b(?:sin|cos|tan|sine|cosine|tangent)\s*(?:of\s*)?\(?\s*[-+]?\d") and not has(
            r"°|degrees?|radians?|π|\bpi\b"):
        return "angle_unit"
    if not ctx.log_base and has(r"\b(?:log|logarithm)\b") and not has(r"\b(?:base|natural log|common log)\b|logarithm (?:of|to) base"):
        return "log_base"
    if not ctx.increasing and has(r"\bincreasing\b") and not has(
            r"\b(?:strictly|weakly|nondecreasing|nonincreasing|strict|ties)\b"):
        return "increasing"
    if not ctx.parallel_edges and has(r"\b(?:edges?|vertices|vertex|graphs?)\b") and has(
            r"\b(?:edges?|degree)\b") and not has(r"\b(?:simple|multigraph|parallel|multiple edges)\b"):
        return "parallel_edges"
    if ctx.natural_start is None and has(r"\bnatural(?:s| numbers?)?\b") and not has(
            r"(?:positive|nonzero|non-zero) natural|\bzero (?:included|excluded)|\bnatural log"):
        return "natural_start"
    if not ctx.division and has(r"\b(?:reciprocal|inverse of [a-z]|its inverse|divided by [a-z]|over [a-z])\b|/\s*[a-z]\b") and not has(
            r"\b(?:positive|nonzero|non-zero|negative|excluding zero|except zero|nonvanishing)\b|(?:≠|!=|>|<)\s*0\b"):
        return "division"
    if ctx.sequence_start is None and has(r"\b(?:terms?|entries|sequence|entry)\b") and not has(
            r"\b(?:index|indices|indexed|starting|starts?|after|eventually|finite)\b|from (?:zero|one|\d)|a\(n\)") and not has(
            r"\b(?:sum of|like terms|quadratic term)\b"):
        return "sequence_start"
    if not ctx.default_domain and has(r"\b(?:solve|roots? of|solutions? (?:does|of|to)|vanish|zeros? of)\b") and not has(
            r"\b(?:natural|integer|rational|real|complex)s?\b|[ℕℤℚℝℂ]"):
        return "default_domain"
    # Mathematical disjunction defaults to inclusive. A choice of objects may have a cardinality constraint.
    if has(r"^(?:choose|pick|select|take) .+\bor\b") and not has(r"both|exactly one|at least one|either one|inclusive|such that|satisfying"):
        return "alternatives"
    return None


def issue_topic(issue):
    """Shared compatibility adapter for the frozen parser's unstructured questions."""
    if not issue or not issue.question:
        return ""
    q = issue.question.casefold()
    for key, fragment in [("sequence_start","sequence begin"), ("sequence_start","index does"),
                          ("sequence_domain","type of values"), ("natural_start","include zero"),
                          ("default_domain","which number domain"), ("default_domain","should the variable"),
                          ("endpoints","endpoints"), ("grouping","grouped"), ("dependency","depend on")]:
        if fragment in q:
            return key
    return issue.kind
