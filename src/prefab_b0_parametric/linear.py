"""Small solver-neutral exact MILP specification and assignment audit."""
from dataclasses import dataclass, field
from fractions import Fraction as F


@dataclass
class Expr:
    terms: dict[str, F] = field(default_factory=dict)
    constant: F = F(0)

    def __add__(self, other):
        other = other if isinstance(other,Expr) else Expr({},F(other))
        terms = self.terms.copy()
        for key,value in other.terms.items():
            terms[key] = terms.get(key,F(0))+value
        return Expr({k:v for k,v in terms.items() if v},self.constant+other.constant)

    __radd__ = __add__

    def __mul__(self, factor):
        factor = F(factor)
        return Expr({k:v*factor for k,v in self.terms.items() if v*factor},self.constant*factor)

    __rmul__ = __mul__

    def __sub__(self, other):
        return self + (-1)*(other if isinstance(other,Expr) else Expr({},F(other)))

    def __rsub__(self, other):
        return (-1)*self+other

    def value(self, assignment):
        return self.constant+sum((coef*F(assignment[k]) for k,coef in self.terms.items()),F(0))


@dataclass
class LinearModel:
    variables: dict = field(default_factory=dict)
    rows: list = field(default_factory=list)
    objectives: list = field(default_factory=list)
    metadata: dict = field(default_factory=dict)
    _row_names: set = field(default_factory=set, repr=False)

    def var(self,name,lb=0,ub=None,integer=True,stage="PRE"):
        if name in self.variables:
            raise ValueError("duplicate variable")
        self.variables[name] = dict(lb=F(lb),ub=None if ub is None else F(ub),integer=integer,stage=stage)
        return Expr({name:F(1)})

    def row(self,name,left,sense,right=0):
        if sense not in ("=","<=") or name in self._row_names:
            raise ValueError("invalid/duplicate row")
        self._row_names.add(name)
        self.rows.append((name,left-right,sense))

    def audit(self,assignment):
        if set(assignment) != set(self.variables):
            raise ValueError("assignment columns must exactly match direct specification")
        errors = []
        for name,spec in self.variables.items():
            value = F(assignment[name])
            if (value < spec["lb"] or spec["ub"] is not None and value > spec["ub"]
                    or spec["integer"] and value.denominator != 1):
                errors.append(name)
        errors += [name for name,expr,sense in self.rows if
                   (expr.value(assignment) != 0 if sense == "=" else expr.value(assignment) > 0)]
        return errors

    def to_dict(self):
        def expression(expr):
            return dict(terms={k:str(v) for k,v in sorted(expr.terms.items())},constant=str(expr.constant))
        return dict(metadata=self.metadata,
            variables={k:{a:str(v) if isinstance(v,F) else v for a,v in s.items()} for k,s in self.variables.items()},
            rows=[dict(name=n,sense=s,expression=expression(e)) for n,e,s in self.rows],
            objectives=[dict(sense=s,expression=expression(e)) for s,e in self.objectives],
            execution_authorized=False)
