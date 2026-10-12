"""Experimental proof-preserving normalization and batching; no CirTV edits."""

from cvc5 import Kind


class ExpansionLimit(Exception):
    pass


class PolynomialKeys:
    def __init__(self, prime, limit=4096):
        self.prime = prime
        self.limit = limit
        self.variables = {}
        self.cache = {}

    def add(self, a, b, scale=1):
        result = dict(a)
        for monomial, coefficient in b.items():
            value = (result.get(monomial, 0) + scale * coefficient) % self.prime
            if value:
                result[monomial] = value
            else:
                result.pop(monomial, None)
        if len(result) > self.limit:
            raise ExpansionLimit()
        return result

    def polynomial(self, term):
        if term in self.cache:
            return self.cache[term]
        kind = term.getKind()
        if term.isFiniteFieldValue():
            value = int(term.getFiniteFieldValue()) % self.prime
            result = {(): value} if value else {}
        elif kind == Kind.CONSTANT and term.getSort().isFiniteField():
            index = self.variables.setdefault(term, len(self.variables))
            result = {(index,): 1}
        elif kind == Kind.FINITE_FIELD_NEG:
            result = {m: (-c) % self.prime for m, c in self.polynomial(term[0]).items()}
        elif kind == Kind.FINITE_FIELD_ADD:
            result = {}
            for child in term:
                result = self.add(result, self.polynomial(child))
        elif kind == Kind.FINITE_FIELD_MULT:
            result = {(): 1}
            for child in term:
                right = self.polynomial(child)
                if len(result) * len(right) > self.limit:
                    raise ExpansionLimit()
                product = {}
                for a, ca in result.items():
                    for b, cb in right.items():
                        key = tuple(sorted(a + b))
                        product[key] = (product.get(key, 0) + ca * cb) % self.prime
                result = {m: c for m, c in product.items() if c}
        else:
            raise ExpansionLimit()
        self.cache[term] = result
        return result

    def key(self, formula):
        if formula.getKind() != Kind.EQUAL or not formula[0].getSort().isFiniteField():
            return None
        try:
            difference = self.add(self.polynomial(formula[0]), self.polynomial(formula[1]), -1)
        except (ExpansionLimit, RecursionError):
            return None
        if not difference:
            return ()
        terms = sorted(difference.items())
        factor = pow(terms[0][1], -1, self.prime)
        return tuple(
            (monomial, coefficient * factor % self.prime) for monomial, coefficient in terms
        )

    def unmatched(self, premises, goals):
        exact = set(premises)
        keys = {key for f in premises if (key := self.key(f)) is not None}
        matched, pending, methods = [], [], {}
        for i, goal in enumerate(goals):
            if goal in exact:
                matched.append(i)
                methods[i] = "identical_term"
                continue
            key = self.key(goal)
            if key is not None and (key == () or key in keys):
                matched.append(i)
                methods[i] = "polynomial_identity" if key == () else "nonzero_scalar_multiple"
            else:
                pending.append(i)
        return matched, pending, methods


class ContextPolynomialKeys(PolynomialKeys):
    """Use only variable equalities/constants entailed by this direction's premises."""

    def prepare(self, premises):
        self.parent = {}
        constants = []
        for formula in premises:
            if formula.getKind() != Kind.EQUAL or not formula[0].getSort().isFiniteField():
                continue
            try:
                poly = self.add(self.polynomial(formula[0]), self.polynomial(formula[1]), -1)
            except (ExpansionLimit, RecursionError):
                continue
            variables = [(m[0], c) for m, c in poly.items() if len(m) == 1]
            if any(len(m) > 1 for m in poly):
                continue
            if len(variables) == 2 and () not in poly:
                (a, ca), (b, cb) = variables
                if (ca + cb) % self.prime == 0:
                    a, b = self.find(a), self.find(b)
                    if a != b:
                        self.parent[max(a, b)] = min(a, b)
            elif len(variables) == 1:
                a, ca = variables[0]
                constants.append((a, (-poly.get((), 0) * pow(ca, -1, self.prime)) % self.prime))
        self.constants = {}
        for a, value in constants:
            root = self.find(a)
            if root in self.constants and self.constants[root] != value:
                raise ValueError("Contradictory alias constants; leave to original solver")
            self.constants[root] = value

    def find(self, a):
        trail = []
        while a in self.parent:
            trail.append(a)
            a = self.parent[a]
        for b in trail:
            self.parent[b] = a
        return a

    def key(self, formula):
        if formula.getKind() != Kind.EQUAL or not formula[0].getSort().isFiniteField():
            return None
        try:
            poly = self.add(self.polynomial(formula[0]), self.polynomial(formula[1]), -1)
        except (ExpansionLimit, RecursionError):
            return None
        result = {}
        for monomial, coefficient in poly.items():
            variables = []
            for a in monomial:
                root = self.find(a)
                if root in self.constants:
                    coefficient = coefficient * self.constants[root] % self.prime
                else:
                    variables.append(root)
            key = tuple(sorted(variables))
            result[key] = (result.get(key, 0) + coefficient) % self.prime
        terms = sorted((m, c) for m, c in result.items() if c)
        if not terms:
            return ()
        factor = pow(terms[0][1], -1, self.prime)
        return tuple((m, c * factor % self.prime) for m, c in terms)

    def unmatched(self, premises, goals):
        self.prepare(premises)
        return super().unmatched(premises, goals)
