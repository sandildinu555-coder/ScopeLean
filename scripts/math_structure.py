"""Small prefix-tree language for producing fixtures, never for parsing user text."""
import json
import re

DOMAINS = {"Nat": "natural number (zero included)", "Pos": "positive natural number",
           "Int": "integer", "Rat": "rational number", "Real": "real number",
           "Seq": "integer sequence indexed from zero", "Func": "integer self-map"}
SYMBOLS = dict(zip(DOMAINS, ["ℕ", "ℕ", "ℤ", "ℚ", "ℝ", "(ℕ → ℤ)", "(ℤ → ℤ)"]))
TYPES = dict(zip(DOMAINS, ["Nat", "Nat", "Int", "Rat", "Real", "(Nat → Int)", "(Int → Int)"]))
BIND = {"all": "∀", "some": "∃", "unique": "∃!"}
LOGIC = {"and": "∧", "or": "∨", "if": "→"}
REL = ("=", "≠", "<", ">", "≤", "≥")
OPS = set(BIND) | set(LOGIC) | set(REL) | {"not", "+", "*", "^", "apply"}


def encode(tree):
    return json.dumps(tree, ensure_ascii=False, separators=(",", ":"))


def nodes(t):
    if isinstance(t, list):
        yield t
        for child in t[1:]:
            yield from nodes(child)


def check(t, env=None):
    """Infer sorts. Numerals take the type of their peer, never coerce variables."""
    env = {} if env is None else env
    if type(t) is int and 0 <= t <= 10000:
        return "literal"
    if isinstance(t, str) and t in env:
        return env[t]
    if not isinstance(t, list) or not t or not isinstance(t[0], str) or t[0] not in OPS:
        raise ValueError(f"Invalid operator or unbound term {t}")
    op = t[0]
    if len(t) != (4 if op in BIND else 2 if op == "not" else 3):
        raise ValueError("Wrong arity")
    if op in BIND:
        _, x, d, body = t
        if not isinstance(x, str) or not re.fullmatch("[a-z]", x) or x in env or d not in DOMAINS:
            raise ValueError("Invalid binder")
        if check(body, {**env, x: "Nat" if d == "Pos" else d}) != "Prop":
            raise ValueError("Expected predicate")
        return "Prop"
    sorts = [check(x, env) for x in t[1:]]
    if op in LOGIC or op == "not":
        if set(sorts) != {"Prop"}:
            raise ValueError("Expected propositions")
        return "Prop"
    a, b = sorts
    if op == "apply":
        if a not in ("Seq", "Func") or b not in ("literal", "Nat" if a == "Seq" else "Int"):
            raise ValueError("Wrong function argument")
        return "Int"
    if op == "^" and b not in ("Nat", "literal"):
        raise ValueError("Expected natural exponent")
    concrete = set(sorts[:1] if op == "^" else sorts) - {"literal"}
    if len(concrete) > 1 or not concrete <= {"Nat", "Int", "Real", "Rat"}:
        raise ValueError("Mixed or nonnumeric operands")
    return "Prop" if op in REL else next(iter(concrete), "literal")


def canonical(t, env=None):
    """Alpha-normal form with de Bruijn-style binder positions."""
    env = {} if env is None else env
    if not isinstance(t, list):
        return env.get(t, t)
    if t[0] in BIND:
        op, x, d, body = t
        return [op, d, canonical(body, {**env, x: f"v{len(env)}"})]
    return [t[0], *(canonical(c, env) for c in t[1:])]


def render(t, lean=False):
    if not isinstance(t, list):
        return str(t)
    op = t[0]
    if op in BIND:
        _, x, d, body = t
        if d == "Pos":
            body = ["if" if op == "all" else "and", [">", x, 0], body]
        domain = (TYPES if lean else SYMBOLS)[d]
        return f"({BIND[op]} {x} : {domain}, {render(body, lean)})"
    a = render(t[1], lean)
    if op == "not":
        return f"(¬ {a})"
    b = render(t[2], lean)
    if op == "apply":
        return f"({a} {b})" if lean else f"{a}({b})"
    return f"({a} {LOGIC.get(op, op)} {b})"


def latex(t):
    text = render(t)
    for sym, token in zip("∀∃ℕℤℚℝ→∧∨≤≥≠¬*", [
            "forall", "exists", "mathbb{N}", "mathbb{Z}", "mathbb{Q}", "mathbb{R}",
            "to", "land", "lor", "le", "ge", "ne", "neg", "cdot"]):
        text = text.replace(sym, "\\" + token + " ")
    return re.sub(r"\^ (\d+)", r"^{\1}", text)


def validate(t):
    if check(t) != "Prop" or json.loads(encode(t)) != t:
        raise ValueError("Expected serializable proposition")
    return t
