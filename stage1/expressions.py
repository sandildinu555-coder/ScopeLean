"""Controlled predicate grammar. No eval, execution or implicit coercions."""
import re

from .model import COMPARISONS, Issue, unsupported

WORDS = {
    "≥": ["is greater than or equal to", "is at least", "is no smaller than", ">="],
    "≤": ["is less than or equal to", "does not exceed", "is at most", "is no greater than", "<="],
    ">": ["is strictly greater than", "is greater than", "is larger than", "exceeds", "greater than"],
    "<": ["is strictly less than", "is less than", "is smaller than", "is strictly below", "less than"],
    "≠": ["differs from", "is different from", "is unequal to", "is not equal to", "!="],
    "=": ["equals", "is equal to", "coincides with", "is"],
    "≥ 0": ["is nonnegative", "is non-negative"], "> 0": ["is positive"],
    "< 0": ["is negative"], "≠ 0": ["is nonzero", "is non-zero"],
    "→": ["only if", "implies", "is sufficient for", "then"],
    "←": ["whenever", "is necessary for", "provided that", "if"],
    "↔": ["if and only if", "iff", "is equivalent to"],
    "∧": ["and"], "∨": ["or"], "¬": ["not", "it is not the case that"],
    "+": ["plus"], "*": ["times", "·", "×"], "^ 2": ["squared", "²"],
    "0": ["zero"], "1": ["one"], "2": ["two"], "3": ["three"], "4": ["four"],
    "5": ["five"], "6": ["six"], "7": ["seven"], "8": ["eight"], "9": ["nine"],
}
LOOKUP = {w: sym for sym, choices in WORDS.items() for w in choices}
PHRASES = re.compile("|".join(
    (r"\b" + re.escape(w) + r"\b" if w[0].isalpha() else re.escape(w))
    for w in sorted(LOOKUP, key=len, reverse=True)), re.I)
TOKEN = re.compile(r"[0-9]+|[A-Za-z]+|[^\s]")


def tokens(text):
    text = re.sub(r"\b(?:the )?square of ([a-zA-Z])\b", r"(\1 ^ 2)", text, flags=re.I)
    text = re.sub(r"\btwice ([a-zA-Z])\b", r"(2 * \1)", text, flags=re.I)
    text = re.sub(r"\b([a-zA-Z]) (?:lies|is) strictly between (\w+) and (\w+)",
                  r"(\1 > \2 and \1 < \3)", text, flags=re.I)
    text = PHRASES.sub(lambda m: " " + LOOKUP[m[0].lower()] + " ", text)
    result = TOKEN.findall(text)
    if len(result) > 128:
        unsupported("Split this expression into shorter clauses.")
    return result


def top(ts, operators):
    level = 0
    indices = []
    for i, token in enumerate(ts):
        if token == "(":
            level += 1
        elif token == ")":
            level -= 1
        elif not level and token in operators:
            indices.append(i)
        if level < 0:
            unsupported("Unbalanced parentheses.")
    if level:
        unsupported("Unbalanced parentheses.")
    return indices


def unwrap(ts):
    while ts and ts[0] == "(" and ts[-1] == ")":
        level = 0
        for i, tok in enumerate(ts):
            level += (tok == "(") - (tok == ")")
            if level == 0:
                break
        if i != len(ts)-1:
            break
        ts = ts[1:-1]
    return ts


def number(ts):
    ts = unwrap(ts)
    if not ts:
        unsupported("A numeric operand is missing.")
    if len(ts) == 1:
        if ts[0].isascii() and ts[0].isdigit():
            return int(ts[0])
        if re.fullmatch("[a-zA-Z]", ts[0]):
            return ts[0]
    for op in ("+", "*"):
        positions = top(ts, {op})
        if positions:
            i = positions[-1]
            return [op, number(ts[:i]), number(ts[i+1:])]
    if ts[0] in {"-", "−"}:
        return ["neg", number(ts[1:])]
    powers = top(ts, {"^"})
    if len(powers) == 1:
        i = powers[0]
        return ["^", number(ts[:i]), number(ts[i+1:])]
    if len(ts) == 4 and ts[:2] == ["a","("] and ts[-1] == ")":
        return ["apply", "a", number(ts[2:3])]
    unsupported("Unsupported arithmetic. Use literals, variables, a(n), +, * or a natural power.")


def predicate(ts, exclusive=False):
    ts = unwrap(ts)
    if not ts:
        unsupported("A predicate is missing.")
    arrows = top(ts, {"→", "←", "↔"})
    if arrows:
        if len(arrows) > 1:
            raise Issue("ambiguity", "Multiple implications.", "How should the implications be grouped?")
        i = arrows[0]
        a, b = predicate(ts[:i], exclusive), predicate(ts[i+1:], exclusive)
        if ts[i] == "←":
            return ["if", b, a]
        return ["iff" if ts[i] == "↔" else "if", a, b]
    joins = top(ts, {"∧", "∨"})
    if joins:
        if len({ts[i] for i in joins}) > 1 or (exclusive and len(joins)>1):
            raise Issue("ambiguity", "Unclear connective scope.", "Which conditions belong together? Use parentheses.")
        i = joins[0]
        op = "and" if ts[i] == "∧" else "xor" if exclusive else "or"
        return [op, predicate(ts[:i], exclusive), predicate(ts[i+1:], exclusive)]
    if ts[0] == "¬":
        return ["not", predicate(ts[1:])]
    relations = top(ts, COMPARISONS)
    if len(relations) == 2:
        i, j = relations
        return ["and", predicate(ts[:j]), predicate(ts[i+1:])]
    if len(relations) != 1:
        unsupported("Expected a comparison or a supported sign predicate.")
    i = relations[0]
    return [ts[i], number(ts[:i]), number(ts[i+1:])]


def parse_predicate(text):
    conditional = re.fullmatch(r"if (.+?),? then (.+)", text, flags=re.I)
    if conditional:
        return ["if", parse_predicate(conditional[1]), parse_predicate(conditional[2])]
    text = re.sub(r"^either ", "", text, flags=re.I)
    suffix = re.search(r",? but not both$", text, flags=re.I)
    ts = tokens(text[:suffix.start()] if suffix else text)
    if suffix and (ts.count("∨") != 1 or any(v in ts for v in ["→","←","↔"])):
        unsupported("The exclusive alternative must have two branches.")
    return predicate(ts, bool(suffix))
