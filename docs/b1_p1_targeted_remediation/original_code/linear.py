"""Exact sparse model and rational assignment verification; no solver dependency."""
from dataclasses import dataclass, field
from fractions import Fraction as F
import hashlib
import json


@dataclass
class Expr:
    terms: dict = field(default_factory=dict)
    constant: F = F(0)

    def __add__(self, other):
        other = other if isinstance(other, Expr) else Expr({}, F(other))
        terms = self.terms.copy()
        for k, v in other.terms.items():
            terms[k] = terms.get(k, F(0)) + v
        return Expr({k: v for k, v in terms.items() if v}, self.constant + other.constant)

    __radd__ = __add__

    def __mul__(self, scale):
        scale = F(scale)
        return Expr({k: v * scale for k, v in self.terms.items() if v * scale}, self.constant * scale)

    __rmul__ = __mul__

    def __sub__(self, other):
        return self + (-1) * (other if isinstance(other, Expr) else Expr({}, F(other)))

    def __rsub__(self, other):
        return (-1) * self + other

    def value(self, assignment):
        return self.constant + sum((v * F(assignment[k]) for k, v in self.terms.items()), F(0))


@dataclass
class Model:
    variables: dict = field(default_factory=dict)
    rows: list = field(default_factory=list)
    objectives: list = field(default_factory=list)
    metadata: dict = field(default_factory=dict)

    def var(self, name, ub, stage):
        if name in self.variables or F(ub) < 0:
            raise ValueError('duplicate/negative variable domain')
        self.variables[name] = dict(lb=0, ub=str(ub), integer=True, stage=stage)
        return Expr({name: F(1)})

    def row(self, name, expression, sense='<=', rhs=0):
        if sense not in ('<=', '='):
            raise ValueError('row sense')
        self.rows.append((name, expression - rhs, sense))

    def audit(self, values):
        if set(values) != set(self.variables):
            raise ValueError('assignment identity mismatch')
        errors = [k for k, v in values.items() if F(v).denominator != 1 or not 0 <= F(v) <= F(self.variables[k]['ub'])]
        errors += [name for name, e, s in self.rows if s == '=' and e.value(values) != 0]
        errors += [name for name, e, s in self.rows if s == '<=' and e.value(values) > 0]
        return errors

    def to_dict(self):
        def expr(e):
            return dict(terms={k: str(v) for k, v in e.terms.items()}, constant=str(e.constant))
        return dict(variables=self.variables, rows=[dict(name=n, expression=expr(e), sense=s) for n, e, s in self.rows],
                    objectives=[dict(sense=s, expression=expr(e)) for s, e in self.objectives], metadata=self.metadata)

    def fingerprint(self):
        return hashlib.sha256(json.dumps(self.to_dict(), sort_keys=True, ensure_ascii=False).encode()).hexdigest()

    def statistics(self):
        return dict(integer_variables=len(self.variables), constraints=len(self.rows),
                    nonzeros=sum(len(e.terms) for _, e, _ in self.rows),
                    first_stage_variables=sum(v['stage'] == 'PRE' for v in self.variables.values()))
