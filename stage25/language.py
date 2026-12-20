"""Conservative English transformations into the frozen typed grammar."""
import re
from stage1.parser import DOMAIN
from stage1.model import Issue
from .context import ask

NOUN = rf"(?:(?:positive|negative|nonzero|nonnegative) )?{DOMAIN}(?: \(zero (?:included|excluded)\))?"
QUANT = r"(?:each|any|every|all)"
NUMBERS = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty".split()
N = r"(?:[0-9]+|" + "|".join(NUMBERS) + ")"
VALUE = rf"(?:{N}|[a-z])"
REL = {"greater than":">", "larger than":">", "less than":"<", "smaller than":"<",
       "above":">", "below":"<", "at least":"≥", "at most":"≤", "no greater than":"≤",
       "no more than":"≤", "no less than":"≥", "equal to":"=", "different from":"≠"}


def number(s):
    return str(NUMBERS.index(s.lower())) if s.lower() in NUMBERS else s


def match(pattern, s):
    return re.fullmatch(pattern, s, re.I)


def verbal_math(s):
    """Translate local arithmetic phrases only when the operands are delimited."""
    replacements = {"multiplied by":"*", "coincides with":"equals",
                    "does not exceed":"is at most", "is no smaller than":"is at least",
                    "is not zero":"is nonzero", "is never negative":"is nonnegative",
                    "is not negative":"is nonnegative", "is not positive":"is at most zero",
                    "is strictly positive":"is positive", "falls below":"is less than",
                    "increased by":"+", "is above":"is greater than", "is below":"is less than",
                    "is no more than":"is at most", "is no less than":"is at least",
                    "is strictly above":"is greater than", "is strictly below":"is less than",
                    "is larger than":"is greater than", "is smaller than":"is less than",
                    "is more than":"is greater than", "must exceed":"exceeds"}
    for phrase, replacement in replacements.items():
        if phrase in s.lower():
            s = re.sub(rf"\b{phrase}\b", replacement, s, flags=re.I)
    for name, symbol in (("sum","+"),("product","*")):
        s = re.sub(rf"\b(?:the )?{name} of ({VALUE}) and ({VALUE})\b",
                   lambda m: f"({number(m[1])} {symbol} {number(m[2])})", s, flags=re.I)
    s = re.sub(r"\b(?:the )?(?:double of|twice|twice the value of) ([a-z])\b",
               r"(2 * \1)", s, flags=re.I)
    s = re.sub(r"\b([a-z]) cubed\b", r"(\1 ^ 3)", s, flags=re.I)
    s = re.sub(r"\b([a-z]) (?:raised )?to the power (?:of )?("+N+r")\b",
               lambda m:f"({m[1]} ^ {number(m[2])})", s, flags=re.I)
    return re.sub(r"\b(?:"+"|".join(NUMBERS[10:])+r")\b",lambda m:number(m[0]), s,flags=re.I)


def sequence(s, ctx):
    """Keep index zero separate from the type of values assumed for a."""
    m = match(rf"(?:from index ({N}) (?:onward[s]?|on),? )?(?:every|each|all) "
              rf"(?:terms?|entries|entry) of (?:the sequence )?a(?: (?:at|with) index ({N}) or (?:higher|greater))? "
              rf"(?:is|are) (.+)", s)
    if m:
        if m[1] and m[2]:
            raise Issue("ambiguity", "Two starting indices.", "Which first index applies to this claim?")
        start = int(number(m[1] or m[2])) if (m[1] or m[2]) else ctx.sequence_start
        if start is None:
            raise ask("sequence_start")
        if ctx.sequence_start == 1 and start == 0:
            raise Issue("context_conflict","Index zero was explicitly included.","Does the sequence start at zero?")
        if not ctx.sequence_domain:
            raise ask("sequence_domain")
        # Natural indices are zero based internally, even if the author's scalars start at one.
        return start, verbal_math("a(n) is " + m[3])
    return None


def binders(s, ctx):
    """Resolve fixed and per-input witnesses before replacing any local comparison words."""
    m = match(rf"(?:a|an|one) (?:(?:single|fixed|common) )?({NOUN}) ([a-z]) "
              r"(?:can be|may be|is) (?:fixed|chosen|selected|found) (?:so|such) that (.+)", s)
    if m:
        s = f"there exists a {m[1]} {m[2]} such that {m[3]}"
    m = match(rf"(?:there (?:exists|is) |some |an? )?(?:an? )?(single |fixed |common )?({NOUN}) ([a-z]) "
              rf"(?:works|suffices) for (?:all|every|each) ({NOUN})s? ([a-z]), (.+)", s)
    if m:
        fixed = f"there exists a {m[2]} {m[3]}"
        universal = f"for every {m[4]} {m[5]}"
        if not m[1] and ctx.dependency is None and not s.lower().startswith(("some ", "there ")):
            raise ask("dependency")
        if m[1] and ctx.dependency=="per_input":
            raise Issue("context_conflict","A single witness conflicts with per-input scope.",
                        "Must one witness work uniformly or may it vary?")
        first, second = (universal, fixed) if ctx.dependency=="per_input" and not m[1] else (fixed, universal)
        return f"{first}, {second}, {m[6]}"
    m = match(rf"(.+? such that )(.+?) (?:is an? |is the |)(upper|lower) bound (?:for|on) (?:all|the) ({DOMAIN})s", s)
    if not m:
        m = match(rf"(.+? such that )(.+?) bounds (?:all|the) ({DOMAIN})s from (above|below)", s)
        if m:
            bound = "≥" if m[4].lower()=="above" else "≤"
            free = fresh(s)
            return f"{m[1]}for every {m[3]} {free}, {m[2]} {bound} {free}"
    else:
        bound = "≥" if m[3].lower()=="upper" else "≤"
        free = fresh(s)
        return f"{m[1]}for every {m[4]} {free}, {m[2]} {bound} {free}"
    return s


def fresh(s):
    for v in "yzuvwtpq":
        if not re.search(rf"\b{v}\b", s):
            return v
    raise Issue("unsupported_syntax", "No fresh name available for an implicit binder.")


def implicit(s):
    m = match(rf"(?:each|any|every) ({NOUN}) squared (is .+|exceeds .+)",s)
    if m:
        return f"for every {m[1]} x, the square of x {m[2]}"
    m = match(rf"(?:the )?square of (?:an?|every|any|each) ({NOUN}) (is .+|exceeds .+)", s)
    if m:
        return f"for every {m[1]} x, the square of x {m[2]}"
    m = match(rf"(?:each|any|every) ({NOUN}) has an? ({NOUN}) ({N}) (?:greater|larger|more) than (?:it|itself)", s)
    if m:
        return f"for every {m[1]} x, there exists a {m[2]} y such that y = x + {number(m[3])}"
    m = match(rf"(?:any|each|every) pair of ({DOMAIN})s has a (?:common )?(strict )?(upper|lower) bound in (?:the )?({DOMAIN})s", s)
    if m:
        op = ">" if m[3].lower()=="upper" else "<"
        if not m[2]:
            op += "="
        return f"for every {m[1]} x, for every {m[1]} y, there exists a {m[4]} z, z {op} x and z {op} y"
    m = match(rf"(?:the )?equation (.+?) has (?:a unique|exactly one|precisely one) ({NOUN}) solution", s)
    if m:
        variables = set(re.findall(r"\b[a-zA-Z]\b", m[1]))
        if len(variables) == 1:
            return f"there exists exactly one {m[2]} {variables.pop()} such that {m[1]}"
    m = match(rf"doubling (?:an?|any|every) ({NOUN}) never makes it (smaller|larger)", s)
    if m:
        op = "≥" if m[2].lower()=="smaller" else "≤"
        return f"for every {m[1]} x, x + x {op} x"
    m = match(rf"(?:every|each|any) ({NOUN}) ([a-z]) satisfies exactly one of (?:the )?(?:inequalities|conditions) (.+?) and (.+)", s)
    if m:
        return f"for every {m[1]} {m[2]}, ({m[3]}) or ({m[4]}), but not both"
    m = match(rf"(?:the )?(open|closed) interval [(\[]({N}),\s*({N})[)\]] contains (?:at least one|an?) ({NOUN})", s)
    if m:
        op = "<" if m[1].lower()=="open" else "≤"
        if (op=="<" and ("[" in s or "]" in s)) or (op=="≤" and ("[" not in s or "]" not in s)):
            raise Issue("context_conflict","Interval notation and wording disagree.","Which endpoints belong to the interval?")
        return f"there exists a {m[4]} x, x {'>' if op=='<' else '≥'} {m[2]} and x {op} {m[3]}"
    return s


def normalize(text, ctx):
    """Restrict rewrites to explicit grammatical constructions and preserve variable case."""
    prefix = re.match(r"^(?:(?:show|prove|demonstrate) that |(?:decide|determine) whether )", text, re.I)
    s = text[prefix.end():] if prefix else text
    question = match(rf"is (each|every|any) ({NOUN}) (.+)",s)
    if question:
        if question[1].lower()=="any":
            raise Issue("ambiguity", "Any has two readings in a question.",
                        "Is this asking whether some value qualifies or whether every value qualifies?")
        s = f"every {question[2]} x, x is {question[3]}"
    s = re.sub(r"^(?:each|any) ("+NOUN+r") (is|has|lies)\b",r"every \1 \2",s,flags=re.I)
    s = re.sub(r"^there (?:is|exists) (?:a|an) ("+NOUN+r") (?:that|which) ",r"some \1 x, x ",s,flags=re.I)
    negative = match(rf"no ({NOUN}) is (.+)", s)
    if negative:
        x = fresh(s)
        s = f"not there exists a {negative[1]} {x} such that {x} is {negative[2]}"
    s = re.sub(r"^(?:every|each|any) ("+NOUN+r") (exceeds|falls below|equals|differs from) ",r"every \1 x, x \2 ",s,flags=re.I)
    s = re.sub(r"^for (?:any|each|every) pair of ", "any pair of ",s,flags=re.I)
    s = re.sub(r"^(?:regardless of the choice of|given any arbitrary) (?:an? )?",
               "for every ", s, flags=re.I)
    s = re.sub(r"^(?:one can find|we can choose|there is at least one choice of) ", "there exists ", s, flags=re.I)
    s = re.sub(r"^for (each|every|any|all) ([a-z]) (?:in|belonging to) (?:the )?("+DOMAIN+r")s?\b",
               r"for \1 \3 \2", s, flags=re.I)
    s = implicit(binders(s, ctx))
    m = match(rf"((?:for )?{QUANT} {NOUN}) ([a-z]) (above|below|greater than|less than|at least|at most) ({N}) "
              r"(must exceed|is|exceeds) (.+)", s)
    if m:
        s = f"{m[1]} {m[2]} {REL[m[3].lower()]} {number(m[4])}, {m[2]} {m[5]} {m[6]}"
    m = match(rf"((?:for )?(?:{QUANT}|some)|there (?:exists|is) an?|find an?|find all|determine all) ({NOUN})s?(?: ([a-z]))? "
              rf"(?:(?:is|lies) )?(strictly |inclusively )?between ({N}) and ({N})( inclusive| exclusive)?", s)
    if m:
        if not m[4] and not m[7] and not ctx.endpoints:
            raise ask("endpoints")
        if m[4] and m[7] and (m[4].lower()=="strictly ") != (m[7].lower()==" exclusive"):
            raise Issue("context_conflict","The endpoint clauses disagree.","Are the bounds strict or inclusive?")
        closed = (m[4] or "").lower() == "inclusively " or (m[7] or "").lower() == " inclusive" or (
            not m[4] and not m[7] and ctx.endpoints=="closed")
        x = m[3] or "x"
        s = f"{m[1]} {m[2]} {x}, {x} {'≥' if closed else '>'} {number(m[5])} and {x} {'≤' if closed else '<'} {number(m[6])}"
    elif ctx.endpoints and "between" in s.lower():
        left,right = ("≥","≤") if ctx.endpoints=="closed" else (">","<")
        s = re.sub(rf"\b([a-z]) (?:is|lies) between ({N}) and ({N})$",
                   lambda m:f"({m[1]} {left} {number(m[2])} and {m[1]} {right} {number(m[3])})",
                   s, flags=re.I)
    m = match(rf"((?:for )?(?:{QUANT}|some)) ({NOUN})(?: ([a-z]))? is (.+?) (or|and) (.+)", s)
    if m and (any(m[6].lower().startswith(p+" ") for p in REL) or
              match(rf"(?:positive|negative|nonzero|nonnegative|{N})", m[6])):
        x = m[3] or "x"
        s = f"{m[1]} {m[2]} {x}, {x} is {m[4]} {m[5]} {x} is {m[6]}"
    s = re.sub(r"\ba integer\b","an integer", s, flags=re.I)
    return (prefix[0] if prefix else "") + verbal_math(s)
