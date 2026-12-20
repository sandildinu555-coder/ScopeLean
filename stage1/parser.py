"""Rule-based Stage 1. No corpus, labels, generator, or inference service is loaded."""
import re
from difflib import get_close_matches

from .expressions import parse_predicate
from .model import Context, Issue, Result, build, unsupported

SORTS = {"natural": "Nat", "integer": "Int", "rational": "Rat", "real": "Real",
         "ℕ":"Nat", "ℤ":"Int", "ℚ":"Rat", "ℝ":"Real"}
DOMAIN = r"(?:natural(?: number)?|integer|(?:real|rational)(?: number)?|number|[ℕℤℚℝ])"
UNIVERSAL = ("for every choice of", "for every possible value of", "for every", "for each",
             "for any", "for all", "for arbitrary", "given any", "given an arbitrary",
             "given a freely chosen", "for an arbitrary", "any", "every", "each", "∀")
EXISTENTIAL = ("there exists at least one", "there is at least one", "there exists some",
               "there is some", "there exists", "there exist", "there is", "there are",
               "we may select", "one can choose", "we can find", "for some", "some", "∃")
UNIQUE = ("there exists exactly one", "there is exactly one", "there exists a unique",
          "there is a unique", "exactly one", "∃!")
LEADS = {p: q for q, phrases in (("all", UNIVERSAL), ("some", EXISTENTIAL),
                                  ("unique", UNIQUE)) for p in phrases}
LEAD = re.compile(r"^(" + "|".join(map(re.escape, sorted(LEADS, key=len, reverse=True))) + r")\s+", re.I)
DECL = re.compile(rf"^(?:an? )?(?:(positive|nonnegative|nonzero|negative) )?"
                  rf"({DOMAIN})(?: \((zero included|zero excluded)\))? ([a-z])\b", re.I)
TASKS = [(r"(?:prove|show|demonstrate) that ", "proof"),
         (r"(?:find|determine|list) all ", "solutions"),
         (r"(?:find|construct|exhibit|give) ", "witness"),
         (r"(?:decide|determine|check) whether ", "decision"),
         (r"define ", "definition")]


def domain(label, convention, restriction, ctx):
    d = SORTS.get(label.lower().removesuffix(" number")) if label else None
    if d is None:
        d = ctx.default_domain
    if not d:
        raise Issue("missing_context", "Unspecified number domain.",
                    "Should the variable range over naturals, integers, rationals or reals?")
    if convention and d != "Nat":
        unsupported("The zero convention applies to natural numbers only.")
    if d == "Nat":
        start = {"zero included":0, "zero excluded":1}.get((convention or "").lower())
        if start is not None and ctx.natural_start not in (None, start):
            raise Issue("context_conflict", "Natural-number conventions conflict.",
                        "Does this statement include zero, or should the supplied convention apply?")
        if start is None:
            start = ctx.natural_start
        if start is None and restriction not in {"positive", "nonzero"}:
            raise Issue("missing_context", "Natural-number convention missing.",
                        "Do natural numbers include zero in this source?")
        if start == 1 and restriction not in {"positive", "nonzero"}:
            return d, True
    return d, False


def declaration(text, ctx):
    """Return a typed binder and remaining text. Never case-fold variable names."""
    symbolic = re.match(r"^([a-zA-Z])\s*(?:∈|:)\s*([ℕℤℚℝ])", text)
    plain = DECL.match(text)
    sign = convention = None
    if symbolic:
        x, label = symbolic.groups()
        end = symbolic.end()
    elif plain:
        sign, label, convention, x = plain.groups()
        sign = sign.lower() if sign else None
        end = plain.end()
    else:
        short = re.match(r"^([a-zA-Z])(?=,| such that | >| <| =)", text)
        if not short:
            unsupported("Expected a domain followed by one variable, for example ‘real number x’.")
        x, label, end = short[1], None, short.end()
    d, exclude_zero = domain(label, convention, sign, ctx)
    guards = []
    if exclude_zero:
        guards.append([">", x, 0])
    if sign:
        guards.append([{"positive":">", "nonnegative":"≥", "negative":"<", "nonzero":"≠"}[sign], x, 0])
    rest = text[end:].lstrip()
    guard = re.match(r"^(<=|>=|!=|[<>≤≥≠=])\s*([0-9]+)(?=\s*(?:,|such that\b))", rest, re.I)
    if guard:
        guards.append(parse_predicate(x + " " + guard[0]))
        rest = rest[guard.end():].lstrip()
    if re.match(r"^(?:is |equals |differs |exceeds |lies |squared |[<>=≠≤≥])", rest, re.I):
        rest = x + " " + rest
    else:
        rest = re.sub(r"^(?:,\s*|such that\s+|satisfying\s+|satisfies\s+)", "", rest, flags=re.I)
    if not rest:
        unsupported("A quantified statement needs a predicate.")
    return x, d, guards, rest


def quantify(q, x, d, guards, body):
    for guard in reversed(guards):
        body = ["if" if q == "all" else "and", guard, body]
    return [q, x, d, body]


def implicit(text):
    """Small set of structural idioms without named binders."""
    m = re.fullmatch(rf"every ({DOMAIN}) has an? (larger|smaller|greater) ({DOMAIN})", text, re.I)
    if m:
        op = "<" if m[2].lower() == "smaller" else ">"
        return f"every {m[1]} x, there exists a {m[3]} y such that y {op} x"
    m = re.fullmatch(rf"every ({DOMAIN}) (is .+)", text, re.I)
    if m:
        return f"every {m[1]} x, x {m[2]}"
    m = re.fullmatch(rf"(?:the square of (?:a|an|every) ({DOMAIN})|every ({DOMAIN}) square) (is .+)", text, re.I)
    if m:
        return f"for every {m[1] or m[2]} x, the square of x {m[3]}"
    m = re.fullmatch(rf"(?:the )?(?:open )?interval \((\w+),\s*(\w+)\) contains an? ({DOMAIN})", text, re.I)
    if m:
        return f"there exists a {m[3]} x such that x is strictly between {m[1]} and {m[2]}"
    m = re.fullmatch(rf"(?:the )?(integers|reals|rationals|natural numbers) have (no|a) (least|greatest) element",
                     text, re.I)
    if m:
        d = m[1][:-1]
        op = "≥" if m[3].lower() == "least" else "≤"
        negate = "not " if m[2].lower() == "no" else ""
        return f"{negate}there exists a {d} x such that every {d} y, y {op} x"
    m = re.fullmatch(rf"((?:some|there (?:exists|is)) (?:an? )?{DOMAIN}) (?:(?:lies|is) )?strictly between (.+)", text, re.I)
    if m:
        return f"{m[1]} x such that x is strictly between {m[2]}"
    m = re.fullmatch(rf"(?:find )?({DOMAIN})s? ([a-z]) (?:such that|satisfying|for which) (.+)", text, re.I)
    if m:
        return f"{m[1]} {m[2]}, {m[3]}"
    return text


def sequence(text, ctx):
    """Sequence idioms use explicit index policy independently of the scalar convention."""
    if re.search(r"\bonly fixed points?\b", text, re.I):
        raise Issue("ambiguity", "‘Only’ can express necessity or an exact list.",
                    "Must every listed value also be a fixed point?")
    if re.fullmatch(r"every number occurs infinitely often", text, re.I):
        if ctx.default_domain and ctx.sequence_domain:
            if ctx.natural_start is None:
                raise Issue("missing_context", "No natural convention.", "Should indices and natural values include zero?")
            guard = [[">","k",0]] if ctx.default_domain == "Nat" and ctx.natural_start == 1 else []
            return quantify("all", "k", ctx.default_domain, guard,
                            ["all", "N", "Nat", ["some", "i", "Nat",
                             ["and", [">","i","N"], ["=",["apply","a","i"],"k"]]]])
        raise Issue("missing_context", "The range of values is unspecified.",
                    "Which values must recur at arbitrarily large indices?")
    occurrence = re.fullmatch(r"does every positive integer occur", text, re.I)
    no_zero = re.fullmatch(r"no term(?: of (?:the )?sequence)? is (?:zero|0)", text, re.I)
    bound = re.fullmatch(r"(?:is )?(?:the sequence )?a\(n\) bounded (?:from )?(above|below)", text, re.I)
    suffix = re.fullmatch(r"(?:is )?(a\(n\)\s*[≠=<>≤≥]+\s*\d+) for (?:all |every |each )?n(\s*[<>≤≥]+\s*\d+)?", text, re.I)
    positive = re.fullmatch(r"can a\(n\) be positive for some n (above|below) (\d+)", text, re.I)
    if not any((occurrence, no_zero, bound, suffix, positive)):
        return None
    if (no_zero or occurrence) and ctx.sequence_start is None:
        raise Issue("missing_context", "Sequence start missing.", "Does the sequence begin at n = 0 or n = 1?")
    if not ctx.sequence_domain:
        raise Issue("missing_context", "The sequence type is unspecified.", "What type of values does a(n) take?")
    start = ctx.sequence_start
    if start is None and (bound or (suffix and not suffix[2])):
        start = ctx.natural_start
    if start is None and (bound or (suffix and (not suffix[2] or not re.fullmatch(r"\s*>\s*\d+", suffix[2])))
                          or (positive and positive[1].lower()=="below")):
        raise Issue("missing_context", "Index range missing.", "At which natural index does the sequence begin?")
    guard = [[">", "n", 0]] if start == 1 else []
    a = ["apply", "a", "n"]
    if no_zero:
        return quantify("all", "n", "Nat", guard, ["≠", a, 0])
    if occurrence:
        if ctx.sequence_domain not in ("Nat", "Int"):
            unsupported("Embedding integer targets in this sequence type requires an explicit coercion.")
        body = quantify("some", "n", "Nat", guard, ["=", a, "m"])
        return quantify("all", "m", ctx.sequence_domain, [[">","m",0]], body)
    if positive:
        rel = ">" if positive[1].lower() == "above" else "<"
        return quantify("some", "n", "Nat", guard + [[rel, "n", int(positive[2])]], [">", a, 0])
    if suffix:
        if suffix[2]:
            guard.append(parse_predicate("n" + suffix[2]))
        return quantify("all", "n", "Nat", guard, parse_predicate(suffix[1].lower()))
    predicate = ["≤", a, "B"] if bound[1].lower()=="above" else ["≤", "B", a]
    return ["some", "B", ctx.sequence_domain, quantify("all", "n", "Nat", guard, predicate)]


def parse(text, ctx, outer=None, depth=0):
    if depth > 12:
        unsupported("Too many nested clauses.")
    if re.match(r"^(?:not |it is not the case that )", text, re.I) and not outer:
        inner = re.sub(r"^(?:not |it is not the case that )", "", text, flags=re.I)
        return ["not", parse(inner, ctx, depth=depth+1)]
    lead = LEAD.match(text)
    if lead or outer:
        q = outer or LEADS[lead[1].lower()]
        clause = text if outer else text[lead.end():]
        x, d, guards, rest = declaration(clause, ctx)
        if re.match(r"works for ", rest, re.I):
            unsupported("Unsupported trailing quantifier. State the binders in order before the condition.")
        if not re.search(rf"\b{x}\b", rest):
            raise Issue("binding_conflict", f"Unused variable {x}.", f"Which expression should refer to {x}?")
        if ctx.sequence_start == 1 and d == "Nat" and re.search(rf"a\s*\(\s*{x}\s*\)", rest) and not any(
                g[0] == ">" or (g[0] == "≥" and g[2] >= 1) or (g[0] == "≠" and g[2] == 0)
                for g in guards):
            raise Issue("context_conflict", "The binder may include index zero.", "Should this index be restricted to positive naturals?")
        return quantify(q, x, d, guards, parse(rest, ctx, depth=depth+1))
    return parse_predicate(text)


def translate(statement: str, context: Context | None = None) -> Result:
    ctx = context or Context()
    task = "proposition"
    try:
        if not statement.strip() or len(statement) > 1000:
            unsupported("Enter one statement of up to 1,000 characters.")
        text = " ".join(statement.strip().split()).rstrip(".?")
        intro = re.fullmatch(rf"let ([a-z]) be (?:an? )?((?:positive )?{DOMAIN})[.,] (.+)", text, re.I)
        if intro:
            text = intro[3]
        text = text.replace("!=", "≠").replace(">=", "≥").replace("<=", "≤").replace("²", " ^ 2")
        text = re.sub(r"\b(integers|rationals|reals|numbers)(?= [a-z]\b)", lambda m: m[0][:-1], text, flags=re.I)
        if not LEAD.match(text) and text.lower().startswith(("for ", "given ", "there ")):
            first = " ".join(text.lower().split()[:2])
            close = get_close_matches(first, LEADS, n=1, cutoff=0.86)
            if close and first != close[0]:
                raise Issue("uncertain_wording", "Unrecognized quantifier spelling.",
                            f"Did you mean ‘{close[0]}’? Please confirm the binder.")
        for pattern, kind in TASKS:
            m = re.match(pattern, text, re.I)
            if m:
                task = kind
                text = text[m.end():]
                break
        else:
            if statement.rstrip().endswith("?"):
                task = "decision"
        if task == "definition":
            unsupported("Definitions require a signature and defining expression beyond this grammar.")
        if intro:
            if task in ("solutions","witness"):
                unsupported("A construction with external parameters needs a dependent task specification.")
            text = f"for every {intro[2]} {intro[1]}, {text}"
        if re.search(r"\bdistinct\b", text, re.I):
            unsupported("Explicit distinctness constraints are outside the current binder grammar.")
        if re.search(r"\b(?:between)\b", text, re.I) and not re.search(r"\bstrictly between\b", text, re.I):
            raise Issue("ambiguity", "Unspecified interval endpoints.", "Are the endpoints included? Use strict inequalities or explicit bounds.")
        if task == "decision":
            text = re.sub(r"^is there ", "there is ", text, flags=re.I)
        if ctx.sequence_start == 1 and re.search(r"a\s*\(\s*0+\s*\)", text):
            raise Issue("context_conflict", "Index zero is outside the sequence.",
                        "Does the sequence actually start at zero?")
        outer = {"solutions":"solutions", "witness":"some"}.get(task)
        tree = None if outer else sequence(text, ctx)
        if tree is None:
            tree = parse(implicit(text), ctx, outer)
        ast = build(tree, ctx)
        notes = []
        if "∨" in ast.symbol():
            notes.append("Inclusive or permits both alternatives.")
        if task == "witness":
            notes.append("The task requests a witness. Only its mathematical specification is shown.")
        if task == "solutions":
            notes.append("This set describes all solutions. It has not been solved.")
        if task == "proof":
            notes.append("This is a proof obligation. No proof has been attempted.")
        return Result(task, ctx, ast, notes=tuple(notes))
    except Issue as exc:
        return Result(task, ctx, issue=exc)
