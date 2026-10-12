"""Partial extraction: keep opaque formulas and replay premise-only bindings.

No formula is discarded because polynomial extraction failed. Bindings derived
from the convertible premise subset are applied to all original formulas as DAG
substitutions, retaining unexpanded products. Matching is a sufficient proof.
"""

import time

from cvc5 import Kind

from Model.Constraint.Affine import apply_step, binding, canonical
from Model.Constraint.Polynomial import ExpansionLimit, PolynomialKeys


class FactoredKeys:
    """Ring identities without distributing products over nontrivial sums.

    A normalized multi-term sum may become an atom in a product. This loses
    completeness, never soundness: atom equality requires identical definitions.
    """

    def __init__(self, prime, limit=8192):
        self.prime, self.limit = prime, limit
        self.cache, self.atoms = {}, {}

    def atom(self, definition):
        if definition not in self.atoms:
            self.atoms[definition] = len(self.atoms)
        return self.atoms[definition]

    def add(self, a, b, scale=1):
        out = dict(a)
        for m, c in b.items():
            value = (out.get(m, 0) + scale * c) % self.prime
            if value:
                out[m] = value
            else:
                out.pop(m, None)
        if len(out) > self.limit:
            raise ExpansionLimit()
        return out

    def factor(self, poly):
        if not poly:
            return (), 0
        if len(poly) == 1:
            return next(iter(poly.items()))
        terms = sorted(poly.items())
        scale = terms[0][1]
        inv = pow(scale, -1, self.prime)
        shape = tuple((m, c * inv % self.prime) for m, c in terms)
        return (self.atom(("sum", shape)),), scale

    def polynomial(self, t):
        if t in self.cache:
            return self.cache[t]
        k = t.getKind()
        if t.isFiniteFieldValue():
            v = int(t.getFiniteFieldValue()) % self.prime
            out = {(): v} if v else {}
        elif k == Kind.CONSTANT and t.getSort().isFiniteField():
            out = {(self.atom(("variable", t)),): 1}
        elif k == Kind.FINITE_FIELD_ADD:
            out = {}
            for c in t:
                out = self.add(out, self.polynomial(c))
        elif k == Kind.FINITE_FIELD_NEG:
            out = {m: -c % self.prime for m, c in self.polynomial(t[0]).items()}
        elif k == Kind.FINITE_FIELD_MULT:
            factors = [self.polynomial(c) for c in t]
            sums = [f for f in factors if len(f) > 1]
            if len(sums) <= 1:


                out = {(): 1}
                for f in factors:
                    product = {}
                    for a, ca in out.items():
                        for b, cb in f.items():
                            m = tuple(sorted(a + b))
                            product[m] = (product.get(m, 0) + ca * cb) % self.prime
                    out = {m: c for m, c in product.items() if c}
            else:
                monomial = []
                coefficient = 1
                for f in factors:
                    m, v = self.factor(f)
                    monomial.extend(m)
                    coefficient = coefficient * v % self.prime
                out = {tuple(sorted(monomial)): coefficient} if coefficient else {}
        else:
            raise ExpansionLimit()
        self.cache[t] = out
        return out

    def key(self, formula):
        if formula.isBooleanValue():
            return () if formula.getBooleanValue() else None
        if formula.getKind() != Kind.EQUAL or not formula[0].getSort().isFiniteField():
            return None
        try:
            poly = self.add(self.polynomial(formula[0]), self.polynomial(formula[1]), -1)
        except (ExpansionLimit, RecursionError):
            return None
        if not poly:
            return ()
        terms = sorted(poly.items())
        inv = pow(terms[0][1], -1, self.prime)
        return tuple((m, c * inv % self.prime) for m, c in terms)


def reduce_preferred(premises, goals, prime, preferred, limit, max_width, deadline):
    premises, goals = list(premises), list(goals)
    steps = []
    for _ in range(4096):
        if time.monotonic() >= deadline:
            break
        candidates = []
        for i, poly in enumerate(premises):
            if not poly or len(poly) > max_width or any(len(m) > 1 for m in poly):
                continue
            variables = {m[0] for m in poly if m}
            if not variables:
                continue
            wanted = variables & preferred
            pivot = max(wanted or variables)
            candidates.append(
                (len(variables) != 1, not bool(wanted), len(variables), len(poly), i, pivot)
            )
        changed = False
        for *_, i, v in sorted(candidates):
            if time.monotonic() >= deadline:
                break
            try:
                new_p, new_g = apply_step(premises, goals, i, v, prime, limit)
            except ExpansionLimit:
                continue
            steps.append([i, v])
            premises, goals = new_p, new_g
            changed = True
            break
        if not changed:
            break
    keys = {canonical(p, prime) for p in premises}
    matched = [i for i, g in enumerate(goals) if not g or canonical(g, prime) in keys]
    return premises, goals, steps, matched


def adaptive_partial(pp, gg, prime, seconds, opaque_goals, preferred):
    end = time.monotonic() + seconds
    steps = []
    history = []
    matches = []
    for limit, width in [(256, 9), (4096, 32), (65536, 512), (131072, 512)]:
        if time.monotonic() >= end:
            break
        begin = time.monotonic()
        pp, gg, part, matches = reduce_preferred(
            pp, gg, prime, preferred, limit=limit, max_width=width, deadline=end
        )
        steps.extend(part)
        history.append(
            dict(
                limit=limit,
                width=width,
                steps=len(part),
                matched=len(matches),
                seconds=time.monotonic() - begin,
            )
        )

        if not opaque_goals and len(matches) == len(gg):
            break
    return pp, gg, steps, matches, history


def field_term(solver, poly, variables):
    terms = []
    for monomial, c in poly.items():
        factors = [variables[i] for i in monomial]
        if c != 1 or not factors:
            factors.insert(0, solver.FF_number(c))
        terms.append(
            factors[0] if len(factors) == 1 else solver.mkTerm(Kind.FINITE_FIELD_MULT, *factors)
        )
    if not terms:
        return solver.FF_zero()
    return terms[0] if len(terms) == 1 else solver.mkTerm(Kind.FINITE_FIELD_ADD, *terms)


def extract(raw, formulas):
    ids, polys, opaque = [], [], []
    for i, f in enumerate(formulas):
        try:
            if f.isBooleanValue() and f.getBooleanValue():
                poly = {}
            elif f.getKind() != Kind.EQUAL or not f[0].getSort().isFiniteField():
                raise ExpansionLimit()
            else:
                poly = raw.add(raw.polynomial(f[0]), raw.polynomial(f[1]), -1)
        except (ExpansionLimit, RecursionError):
            opaque.append(i)
            continue
        ids.append(i)
        polys.append(poly)
    return ids, polys, opaque


def partial_reduce(solver, premises, goals, proven, deadline, row, publish, preferred=()):
    start = time.monotonic()
    prime = solver.prime()
    report = {"rounds": []}
    row["partial_algebra"] = report

    stop = min(deadline, start + 180)
    for round_index in range(3):
        if time.monotonic() >= stop:
            break
        raw = PolynomialKeys(prime, limit=4096)
        pi, pp, opaque_p = extract(raw, premises)
        gi, gg, opaque_g = extract(raw, goals)
        detail = {
            "round": round_index,
            "converted_premises": len(pi),
            "opaque_premises": opaque_p,
            "converted_goals": len(gi),
            "opaque_goals": opaque_g,
        }
        report["rounds"].append(detail)
        publish()
        if time.monotonic() >= stop:
            break
        reduced_p, reduced_g, steps, matches, history = adaptive_partial(
            pp,
            gg,
            prime,
            seconds=min(60, stop - time.monotonic()),
            opaque_goals=opaque_g,
            preferred={raw.variables[t] for t in preferred if t in raw.variables},
        )
        detail.update(
            steps=len(steps),
            history=history,
            certificate={"premise_indices": pi, "goal_indices": gi, "steps": steps},
        )
        publish()

        variables = {i: t for t, i in raw.variables.items()}
        rp, rg = pp, gg
        bindings = []
        for i, v in steps:
            rhs = binding(rp[i], v, prime)
            bindings.append((variables[v], field_term(solver, rhs, variables)))
            rp, rg = apply_step(rp, rg, i, v, prime, 131072)
        if (rp, rg) != (reduced_p, reduced_g):
            raise ValueError("Partial affine replay failed")
        detail["replayed"] = True
        proven.update(gi[i] for i in matches)

        replacements = {}
        for variable, rhs in reversed(bindings):
            if replacements:
                rhs = rhs.substitute(list(replacements), list(replacements.values()))
            replacements[variable] = rhs
        if replacements:
            old, new = list(replacements), list(replacements.values())
            premises = [f.substitute(old, new) for f in premises]
            goals = [f.substitute(old, new) for f in goals]

        factored = FactoredKeys(prime)
        pk = {k for f in premises if (k := factored.key(f)) is not None}
        exact = set(premises)
        factor_matches = set()
        for i, g in enumerate(goals):
            if i in proven:
                continue
            key = factored.key(g)
            if g in exact or key is not None and (not key or key in pk):
                factor_matches.add(i)
        proven.update(factor_matches)
        detail.update(factored_proved=len(factor_matches), total_proved=len(proven))
        publish()
        if len(proven) == len(goals) or not steps:
            break
    report["seconds"] = time.monotonic() - start
    if len(proven) < len(goals) and time.monotonic() < deadline:
        from Model.Constraint.FactoredFinish import finish

        premises, goals, proven = finish(
            solver, premises, goals, proven, deadline, row, publish, preferred=preferred
        )
    return premises, goals, proven
