"""Optional diagnostics for Stage 1 output. Never modify or approve a translation."""
from operator import add, mul, eq, ne, lt, le, gt, ge, neg, not_, and_, or_, xor
from .model import DOMAINS

OPS = {"+":add, "*":mul, "neg":neg, "=":eq, "≠":ne, ">":gt, "<":lt, "≥":ge,
       "≤":le, "not":not_, "and":and_, "or":or_, "xor":xor, "iff":eq,
       "if": lambda p, q: not p or q}


def probe(node, x):
    if node.operator == "literal":
        return int(node.name)
    if node.operator == "variable":
        return x
    if node.operator == "^":
        a, b = node.args
        if int(b.name) > 8:
            raise ValueError
        result = probe(a, x) ** int(b.name)
    else:
        if node.operator not in OPS:
            raise ValueError
        result = OPS[node.operator](*(probe(arg, x) for arg in node.args))
    if result.bit_length() > 2048:
        raise ValueError
    return result


def diagnostics(node):
    if node.operator != "all":
        return {}
    out = {}
    body = node.args[0]
    if body.operator == "if":
        premise, conclusion = body.args
        if node.domain == "Nat" and premise.prefix() == ["≥", node.name, 0]:
            out["optional_simplification"] = f"∀ {node.name} ∈ ℕ, {conclusion.symbol()}"
        elif conclusion.operator == "if" and premise == conclusion.args[0]:
            out["optional_simplification"] = f"∀ {node.name} ∈ {DOMAINS[node.domain]}, {conclusion.symbol()}"
    for x in (0,1,2,3,4,-1,-2):
        if x < 0 and node.domain == "Nat":
            continue
        try:
            if not probe(body, x):
                out["validity_warning"] = f"Counterexample at {node.name} = {x}. The original claim is preserved."
                break
        except ValueError:
            break
    return out
