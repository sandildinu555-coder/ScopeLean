"""Typed mathematics and its checked construction from prefix expressions."""
from dataclasses import asdict, dataclass
from typing import Literal

DOMAINS = {"Nat": "ℕ", "Int": "ℤ", "Rat": "ℚ", "Real": "ℝ"}
BINDERS = {"all": "∀", "some": "∃", "unique": "∃!", "solutions": "℘"}
LOGIC = {"if":"→", "iff":"↔", "and":"∧", "or":"∨", "xor":"⊻", "not":"¬"}
COMPARISONS = {"=", "≠", "<", ">", "≤", "≥"}
Task = Literal["proposition", "proof", "witness", "solutions", "decision", "definition"]


@dataclass(frozen=True)
class Context:
    default_domain: str | None = None
    natural_start: int | None = None
    sequence_domain: str | None = None
    sequence_start: int | None = None

    def __post_init__(self):
        for d in (self.default_domain, self.sequence_domain):
            if d is not None and (not isinstance(d, str) or d not in DOMAINS):
                raise ValueError("Choose Nat, Int, Rat or Real.")
        for i in (self.natural_start, self.sequence_start):
            if i is not None and (type(i) is not int or i not in (0, 1)):
                raise ValueError("Starting values must be 0, 1 or unspecified.")


class Issue(Exception):
    def __init__(self, kind, reason, question=None):
        self.kind, self.reason, self.question = kind, reason, question
        super().__init__(reason)


def unsupported(reason):
    raise Issue("unsupported_syntax", reason)


@dataclass(frozen=True)
class Node:
    operator: str
    sort: str
    args: tuple["Node", ...] = ()
    name: str = ""
    domain: str = ""
    permitted_dependencies: tuple[str, ...] = ()

    def json(self):
        out = {"operator":self.operator, "type":self.sort}
        if self.name:
            out["name"] = self.name
        if self.domain:
            out["domain"] = self.domain
        if self.operator in ("some", "unique"):
            out["permitted_dependencies"] = list(self.permitted_dependencies)
        if self.args:
            out["arguments"] = [a.json() for a in self.args]
        return out

    def prefix(self):
        if self.operator == "variable":
            return self.name
        if self.operator == "literal":
            return int(self.name)
        if self.operator in BINDERS:
            return [self.operator, self.name, self.domain, self.args[0].prefix()]
        if self.operator == "apply":
            return ["apply", self.name, self.args[0].prefix()]
        return [self.operator, *(a.prefix() for a in self.args)]

    def symbol(self):
        op = self.operator
        if not self.args:
            return self.name
        a = self.args[0].symbol()
        if op == "solutions":
            return f"{{{self.name} ∈ {DOMAINS[self.domain]} | {a}}}"
        if op in BINDERS:
            return f"{BINDERS[op]} {self.name} ∈ {DOMAINS[self.domain]}, {a}"
        if op == "apply":
            return f"{self.name}({a})"
        if op == "not":
            return f"¬({a})"
        if op == "neg":
            return f"−({a})"
        b = self.args[1].symbol()
        if op == "^":
            return f"({a}^{b})"
        sign = LOGIC.get(op, "·" if op == "*" else op)
        return f"({a} {sign} {b})"


def build(tree, context: Context) -> Node:
    """Resolve all occurrences in lexical scope, then specialize numeric constants."""
    def scalar(t, env):
        if type(t) is int:
            return None
        if isinstance(t, str):
            if t not in env:
                raise Issue("missing_context", f"{t} is unbound.", f"What binds {t}, and over which domain?")
            return env[t]
        if t[0] == "apply":
            if not context.sequence_domain:
                raise Issue("missing_context", "Unknown sequence type.", "What type of values does a(n) take?")
            return context.sequence_domain
        if t[0] not in {"+", "*", "^", "neg"}:
            unsupported("A numerical expression was expected.")
        types = {scalar(v, env) for v in (t[1:2] if t[0] == "^" else t[1:])} - {None}
        if len(types) > 1:
            raise Issue("type_conflict", "Mixed number types.", "Which common domain should the operands use?")
        return next(iter(types), None)

    def term(t, env, d):
        if type(t) is int:
            return Node("literal", d, name=str(t))
        if isinstance(t, str):
            if scalar(t, env) != d:
                raise Issue("type_conflict", f"Expected {d} for {t}.", f"What is the intended type of {t}?")
            return Node("variable", d, name=t)
        op = t[0]
        if op == "apply":
            return Node(op, d, (term(t[2], env, "Nat"),), name=t[1], domain="Nat")
        if op == "neg" and d == "Nat":
            raise Issue("type_conflict", "Negative terms in a natural expression.", "Should this use a signed domain?")
        if op == "^":
            if type(t[2]) is not int:
                unsupported("Only nonnegative numeral powers are supported.")
            return Node(op, d, (term(t[1], env, d), term(t[2], env, "Nat")))
        return Node(op, d, tuple(term(v, env, d) for v in t[1:]))

    def visit(t, env, universals):
        op = t[0]
        if op in BINDERS:
            _, x, d, body = t
            if d not in DOMAINS:
                unsupported("Unsupported domain.")
            if x in env:
                raise Issue("binding_conflict", f"Repeated binder {x}.",
                            f"Which fresh name should distinguish the second {x}?")
            if x == "a" and "apply" in str(body):
                unsupported("The variable a conflicts with the sequence name.")
            inside = visit(body, {**env, x:d}, universals + ((x,) if op == "all" else ()))
            if inside.sort != "Prop":
                unsupported("Expected a predicate in this binder.")
            return Node(op, f"Set {d}" if op == "solutions" else "Prop", (inside,), x, d,
                        universals if op in ("some", "unique") else ())
        if op in LOGIC:
            children = tuple(visit(c, env, universals) for c in t[1:])
            if any(c.sort != "Prop" for c in children):
                unsupported("Connectives require propositions.")
            return Node(op, "Prop", children)
        if op in COMPARISONS:
            types = {scalar(a, env) for a in t[1:]} - {None}
            if len(types) > 1:
                raise Issue("type_conflict", "Comparison across different domains.",
                            "Which common domain or explicit coercion is intended?")
            d = next(iter(types), context.default_domain)
            if not d:
                raise Issue("missing_context", "No type for constants.", "Which number domain applies?")
            return Node(op, "Prop", tuple(term(c, env, d) for c in t[1:]))
        unsupported("Expected a mathematical relation.")
    return visit(tree, {}, ())


@dataclass(frozen=True)
class Result:
    task: Task
    context: Context
    ast: Node | None = None
    issue: Issue | None = None
    notes: tuple[str, ...] = ()

    def json(self):
        from .inspect_math import diagnostics
        return dict(task=self.task, context=asdict(self.context),
                    diagnostics=diagnostics(self.ast) if self.ast else {},
                    status="translated" if self.ast else "clarify" if self.issue.question else "unsupported",
                    mathematics=self.ast.symbol() if self.ast else None,
                    ast=self.ast.json() if self.ast else None, notes=list(self.notes),
                    category=self.issue.kind if self.issue else None,
                    reason=self.issue.reason if self.issue else None,
                    question=self.issue.question if self.issue else None)
