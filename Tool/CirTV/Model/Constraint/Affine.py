"""Bounded premise-derived affine elimination over a prime field.

Each certificate step names a current premise and solves it for one variable.
The checker replays the steps from the original polynomials, without SMT.
"""

from Model.Constraint.Polynomial import ExpansionLimit


def canonical(poly, prime):
    if not poly:
        return ()
    items = sorted(poly.items())
    scale = pow(items[0][1], -1, prime)
    return tuple((m, c * scale % prime) for m, c in items)


def substitute(poly, variable, rhs, prime, limit):
    result = {}
    for monomial, coefficient in poly.items():
        count = monomial.count(variable)
        partial = {tuple(v for v in monomial if v != variable): coefficient}
        for _ in range(count):
            if len(partial) * len(rhs) > limit:
                raise ExpansionLimit()
            product = {}
            for a, ca in partial.items():
                for b, cb in rhs.items():
                    m = tuple(sorted(a + b))
                    product[m] = (product.get(m, 0) + ca * cb) % prime
            partial = {m: c for m, c in product.items() if c}
        for m, c in partial.items():
            result[m] = (result.get(m, 0) + c) % prime
        if len(result) > limit:
            raise ExpansionLimit()
    return {m: c for m, c in result.items() if c}


def binding(poly, variable, prime):
    if any(len(m) > 1 for m in poly) or (variable,) not in poly:
        raise ValueError("Not an affine premise with the requested pivot")
    scale = -pow(poly[(variable,)], -1, prime)
    return {m: c * scale % prime for m, c in poly.items() if m != (variable,)}


def apply_step(premises, goals, index, variable, prime, limit):
    rhs = binding(premises[index], variable, prime)

    def transform(polys):
        return [
            substitute(p, variable, rhs, prime, limit) if any(variable in m for m in p) else p
            for p in polys
        ]

    return transform(premises), transform(goals)


def reduce(premises, goals, prime, limit=256, max_steps=4096, max_width=9, deadline=None):
    import time

    premises, goals = list(premises), list(goals)
    certificate = []
    for _ in range(max_steps):
        if deadline is not None and time.monotonic() >= deadline:
            break
        candidates = []
        for i, poly in enumerate(premises):
            if poly and all(len(m) <= 1 for m in poly):
                variables = [m[0] for m in poly if m]
                if variables and len(poly) <= max_width:
                    candidates.append((len(variables), len(poly), i, max(variables)))
        changed = False
        for _, _, index, variable in sorted(candidates):
            if deadline is not None and time.monotonic() >= deadline:
                break
            try:
                new_p, new_g = apply_step(premises, goals, index, variable, prime, limit)
            except ExpansionLimit:
                continue
            certificate.append([index, variable])
            premises, goals = new_p, new_g
            changed = True
            break
        if not changed:
            break
    keys = {canonical(p, prime) for p in premises}
    matched = [i for i, g in enumerate(goals) if not g or canonical(g, prime) in keys]
    return premises, goals, certificate, matched


def adaptive(premises, goals, prime, seconds=15):
    import time

    deadline = time.monotonic() + seconds
    steps = []
    history = []
    matched = []
    for limit, width in [(256, 9), (4096, 32), (65536, 512), (131072, 512)]:
        if time.monotonic() >= deadline:
            break
        start = time.monotonic()
        premises, goals, part, matched = reduce(
            premises, goals, prime, limit=limit, max_width=width, deadline=deadline
        )
        steps.extend(part)
        history.append(
            dict(
                limit=limit,
                width=width,
                steps=len(part),
                matched=len(matched),
                seconds=time.monotonic() - start,
            )
        )
        if len(matched) == len(goals):
            break
    return premises, goals, steps, matched, history


def replay(premises, goals, certificate, prime, limit=256):
    for index, variable in certificate:
        premises, goals = apply_step(premises, goals, index, variable, prime, limit)
    return premises, goals
