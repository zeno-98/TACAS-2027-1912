"""Premise-only sparse linear reduction before factored ring matching.

Compiler substitutions supply pivot preferences, never additional premises.
Every echelon row is replayed from its original premise before it is used.
Nonlinear products remain factored; resource limits only leave goals unproved.
"""

import time

from cvc5 import Kind

from Model.Constraint.Partial import FactoredKeys
from Model.Constraint.Polynomial import ExpansionLimit


class SparseLimit(Exception):
    pass


class LinearBasis:
    def __init__(self, prime, preferred, goal_variables, deadline, max_entries=3000000):
        self.prime = prime
        self.preferred = set(preferred)
        self.goal_variables = goal_variables
        self.deadline = deadline
        self.max_entries = max_entries
        self.entries = 0
        self.epoch_start = 0
        self.persistent_entries = 0
        self.compactions = 0
        self.cache = {}
        self.variables = {}
        self.rows = {}
        self.steps = []
        self.resolved = {}

    def check(self):
        if (time.monotonic() >= self.deadline
                or self.entries - self.epoch_start > self.max_entries
                or self.persistent_entries > self.max_entries):
            raise SparseLimit()

    def boundary(self, keys=None, force=False):
        """Release recomputable caches only between complete formulas.

        Rows and their replay records survive. Atom definitions also survive:
        already stored factored keys refer to their stable identifiers.
        """
        self.check()
        if force or self.entries - self.epoch_start >= self.max_entries // 4:
            self.cache.clear()
            self.resolved.clear()
            if keys is not None:
                keys.cache.clear()
            self.epoch_start = self.entries
            self.compactions += 1

    def account(self, n):
        self.entries += n
        self.check()

    def add(self, left, right, scale=1):
        out = dict(left)
        for v, c in right.items():
            value = (out.get(v, 0) + scale * c) % self.prime
            if value:
                out[v] = value
            else:
                out.pop(v, None)
        if len(out) > 8192:
            raise SparseLimit()
        return out

    def linear(self, term):
        self.check()
        if term in self.cache:
            return self.cache[term]
        k = term.getKind()
        if term.isFiniteFieldValue():
            c = int(term.getFiniteFieldValue()) % self.prime
            result = {None: c} if c else {}
        elif k == Kind.CONSTANT and term.getSort().isFiniteField():
            self.variables.setdefault(term, len(self.variables))
            result = {term: 1}
        elif k == Kind.FINITE_FIELD_NEG:
            part = self.linear(term[0])
            result = None if part is None else {v: -c % self.prime for v, c in part.items()}
        elif k == Kind.FINITE_FIELD_ADD:
            result = {}
            for child in term:
                part = self.linear(child)
                if part is None:
                    result = None
                    break
                result = self.add(result, part)
        elif k == Kind.FINITE_FIELD_MULT:
            scalar, nonconstant = 1, None
            result = {}
            for child in term:
                part = self.linear(child)
                if part is None:
                    result = None
                    break
                if not part:
                    result = {}
                    scalar = 0
                    break
                if set(part) <= {None}:
                    scalar = scalar * part.get(None, 0) % self.prime
                elif nonconstant is None:
                    nonconstant = part
                else:
                    result = None
                    break
            if result is not None:
                result = {v: c * scalar % self.prime for v, c in (nonconstant or {None: 1}).items() if c * scalar % self.prime}
        else:
            result = None
        self.account(1 + (len(result) if result is not None else 0))
        self.cache[term] = result
        return result

    def equation(self, formula):
        if formula.getKind() != Kind.EQUAL or not formula[0].getSort().isFiniteField():
            return None
        left, right = self.linear(formula[0]), self.linear(formula[1])
        return None if left is None or right is None else self.add(left, right, -1)

    def rank(self, v):
        return (v in self.goal_variables, v not in self.preferred, self.variables[v])

    def insert(self, formula, index):
        poly = self.equation(formula)
        if poly is None:
            return False
        return self.insert_poly(poly, index)

    def insert_poly(self, poly, index, derived=False):
        for variable in poly:
            if variable is not None:
                self.variables.setdefault(variable, len(self.variables))
        operations = []
        while any(v is not None for v in poly):
            self.check()
            v = min((v for v in poly if v is not None), key=self.rank)
            if v not in self.rows:
                scale = pow(poly[v], -1, self.prime)
                row = {w: c * scale % self.prime for w, c in poly.items()}
                self.account(len(row) + len(operations) + 1)
                self.persistent_entries += len(row) + len(operations) + 1
                self.check()
                self.rows[v] = row
                self.steps.append((index, operations, v, scale, derived))
                self.resolved.clear()
                return False
            coefficient = poly[v]
            operations.append((v, coefficient))
            poly = self.add(poly, self.rows[v], -coefficient)
            if len(operations) > 8192:
                raise SparseLimit()
        if poly.get(None):

            self.steps.append((index, operations, None, 1, derived))
            self.persistent_entries += len(operations) + 1
            self.check()
            return True
        return False

    def replay(self, premises):
        checked = {}
        context = LinearBasis(self.prime, self.preferred, self.goal_variables,
                              self.deadline, self.max_entries)
        context.variables = self.variables
        context.rows = checked
        contradiction = False
        for index, operations, pivot, scale, derived in self.steps:
            self.boundary()
            context.boundary()
            self.check()
            if derived:
                context.resolved.clear()
                poly = normalized_linear(LinearFactoredKeys(context), premises[index])
            else:
                poly = self.equation(premises[index])
            if poly is None:
                raise ValueError("Sparse certificate refers to a nonlinear premise")
            for variable, coefficient in operations:
                poly = self.add(poly, checked[variable], -coefficient)
            poly = {v: c * scale % self.prime for v, c in poly.items()}
            if pivot is None:
                if any(v is not None for v in poly) or not poly.get(None):
                    raise ValueError("Sparse contradiction replay failed")
                contradiction = True
            else:
                if poly != self.rows[pivot] or poly.get(pivot) != 1:
                    raise ValueError("Sparse row replay failed")
                checked[pivot] = poly
        return contradiction

    def resolve(self, variable):
        pending = [(variable, False)]
        while pending:
            self.check()
            v, ready = pending.pop()
            if v in self.resolved:
                continue
            if v not in self.rows:
                self.variables.setdefault(v, len(self.variables))
                self.account(1)
                self.resolved[v] = {v: 1}
                continue
            row = self.rows[v]
            dependencies = [w for w in row if w is not None and w != v]
            if not ready:
                pending.append((v, True))
                pending.extend((w, False) for w in dependencies if w not in self.resolved)
                continue
            result = {None: -row[None] % self.prime} if None in row else {}
            for w in dependencies:
                result = self.add(result, self.resolved[w], -row[w])
            self.account(1 + len(result))
            self.resolved[v] = result
        return self.resolved[variable]


class LinearFactoredKeys(FactoredKeys):
    def __init__(self, basis):
        super().__init__(basis.prime, limit=8192)
        self.basis = basis
        self.definitions = []
        self.atom_entries = 0

    def atom(self, definition):
        if definition not in self.atoms:
            size = 1 if definition[0] == "variable" else 1 + sum(
                1 + len(monomial) for monomial, coefficient in definition[1])
            self.atom_entries += size
            if self.atom_entries > self.basis.max_entries:
                raise SparseLimit()
            index = super().atom(definition)
            self.definitions.append(definition)
            return index
        return self.atoms[definition]

    def polynomial(self, term):
        self.basis.check()
        if term in self.cache:
            return self.cache[term]
        if term.getKind() == Kind.CONSTANT and term.getSort().isFiniteField():
            result = {(() if v is None else (self.atom(("variable", v)),)): c
                      for v, c in self.basis.resolve(term).items()}
            self.cache[term] = result
        else:
            result = super().polynomial(term)
        self.basis.account(1 + len(result))
        if len(result) > self.limit:
            raise ExpansionLimit()
        return result


def normalized_linear(keys, formula):
    """Recognize an affine consequence after earlier verified bindings."""
    key = keys.key(formula)
    if key is None:
        return None
    definitions = keys.definitions
    result = {}
    for monomial, coefficient in key:
        if not monomial:
            result[None] = coefficient
        elif len(monomial) == 1 and definitions[monomial[0]][0] == "variable":
            result[definitions[monomial[0]][1]] = coefficient
        else:
            return None
    return result


def variables(formulas, deadline):
    found, seen, pending = set(), set(), list(formulas)
    while pending:
        if time.monotonic() >= deadline:
            raise SparseLimit()
        t = pending.pop()
        if t in seen:
            continue
        seen.add(t)
        if t.getKind() == Kind.CONSTANT and t.getSort().isFiniteField():
            found.add(t)
        else:
            pending.extend(t)
        if len(seen) > 1000000:
            raise SparseLimit()
    return found


def prove(solver, premises, goals, preferred, deadline, row, publish):
    start = time.monotonic()
    details = {"status": "RUNNING", "proved": 0}
    row["sparse_linear"] = details
    publish()
    matched = set()
    basis = None
    try:
        stop = min(deadline, start + 180)
        basis = LinearBasis(solver.prime(), preferred, variables(goals, stop), stop)
        contradiction = False
        for index, premise in enumerate(premises):
            basis.boundary()
            if basis.insert(premise, index):
                contradiction = True
                break
            if index % 2048 == 0:
                details.update(processed_premises=index + 1, rows=len(basis.rows))
                publish()
        contradiction_checked = basis.replay(premises)
        basis.boundary(force=True)
        details.update(rows=len(basis.rows), replayed=True)
        if contradiction:
            if not contradiction_checked:
                raise ValueError("Unreplayed sparse contradiction")
            matched.update(range(len(goals)))
        else:


            for iteration in range(8):
                keys = LinearFactoredKeys(basis)
                candidates = []
                for i, formula in enumerate(premises):
                    basis.boundary(keys)
                    if normalized_linear(keys, formula):
                        candidates.append(i)
                added = 0
                for index in candidates:
                    basis.boundary()
                    keys = LinearFactoredKeys(basis)
                    poly = normalized_linear(keys, premises[index])
                    if not poly:
                        continue
                    old = len(basis.rows)
                    if basis.insert_poly(poly, index, derived=True):
                        contradiction = True
                        break
                    added += len(basis.rows) - old
                if added or contradiction:
                    contradiction_checked = basis.replay(premises)
                    if contradiction and not contradiction_checked:
                        raise ValueError("Unreplayed derived contradiction")
                details.update(refinement_rounds=iteration + 1, rows=len(basis.rows))
                publish()
                basis.boundary(force=True)
                if contradiction or not added:
                    break
            if contradiction:
                matched.update(range(len(goals)))
                details.update(status="COMPLETE", proved=len(matched), seconds=time.monotonic() - start)
                publish()
                return matched
            keys = LinearFactoredKeys(basis)
            premise_keys = set()
            stored_key_entries = 0
            for formula in premises:
                basis.boundary(keys)
                k = keys.key(formula)
                if k is not None and k not in premise_keys:
                    stored_key_entries += 1 + sum(1 + len(m) for m, c in k)
                    if stored_key_entries > basis.max_entries:
                        raise SparseLimit()
                    premise_keys.add(k)
            for index, goal in enumerate(goals):
                basis.boundary(keys)
                k = keys.key(goal)
                if goal.isBooleanValue() and goal.getBooleanValue() or k is not None and (not k or k in premise_keys):
                    matched.add(index)
                if index % 2048 == 0:
                    details.update(processed_goals=index + 1, proved=len(matched))
                    publish()
        details["status"] = "COMPLETE"
    except (SparseLimit, ExpansionLimit, RecursionError):
        details["status"] = "LIMIT"
    details.update(proved=len(matched), seconds=time.monotonic() - start,
                   cached_entries=basis.entries if basis else 0,
                   cache_compactions=basis.compactions if basis else 0,
                   persistent_entries=basis.persistent_entries if basis else 0)
    publish()
    return matched
