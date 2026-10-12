"""Bounded final matching and wide affine substitutions on intact term DAGs."""

import time

from cvc5 import Kind

from Model.Constraint.Affine import binding, substitute
from Model.Constraint.Partial import FactoredKeys, field_term
from Model.Constraint.Polynomial import PolynomialKeys


def symbols(term):
    seen = set()
    found = set()
    todo = [term]
    while todo:
        t = todo.pop()
        if t in seen:
            continue
        seen.add(t)
        if t.getKind() == Kind.CONSTANT and t.getSort().isFiniteField():
            found.add(t)
        else:
            todo.extend(t)
    return found


def finish(solver, P, G, proven, deadline, report, publish, preferred=()):
    report["factored_finish"] = {"rounds": []}
    details = report["factored_finish"]
    start = time.monotonic()
    stop = min(deadline, start + 90)
    preferred = set(preferred)
    for iteration in range(8):
        if time.monotonic() >= stop:
            break
        r = {"iteration": iteration, "matches": []}
        details["rounds"].append(r)
        chosen = None
        for limit in (131072, 524288):
            raw = PolynomialKeys(solver.prime(), limit=limit)
            keys = set()
            affine = []
            for i, p in enumerate(P):
                if time.monotonic() >= stop:
                    break
                k = raw.key(p)
                if k is not None:
                    keys.add(k)
                    if k and len(k) <= 4096 and all(len(m) <= 1 for m, c in k):
                        affine.append((i, dict(k)))
            for i, g in enumerate(G):
                if i in proven:
                    continue
                k = raw.key(g)
                if k is not None and (not k or k in keys):
                    proven.add(i)
                    r["matches"].append(i)
            r["limit"] = limit
            r["proved"] = len(proven)
            publish()
            if len(proven) == len(G) or time.monotonic() >= stop:
                break
            if affine:
                small_goal_symbols = set()
                for i, g in enumerate(G):
                    if i not in proven:
                        sg = symbols(g)
                        if len(sg) <= 8:
                            small_goal_symbols.update(sg)
                variables = {i: t for t, i in raw.variables.items()}
                candidates = []
                for i, poly in affine:
                    vs = {m[0] for m in poly if m}
                    if not vs:
                        continue
                    goal_vs = {v for v in vs if variables[v] in small_goal_symbols}
                    hint_vs = {v for v in vs if variables[v] in preferred}
                    v = max(goal_vs or hint_vs or vs)
                    candidates.append((not bool(goal_vs), not bool(hint_vs), len(poly), i, v, poly))
                if candidates:
                    *_, index, v, poly = min(candidates, key=lambda x: x[:5])
                    chosen = index, v, poly, variables
                    break
        if len(proven) == len(G) or chosen is None or time.monotonic() >= stop:
            break
        index, v, poly, variables = chosen
        rhs = binding(poly, v, solver.prime())

        if substitute(poly, v, rhs, solver.prime(), 524288):
            raise ValueError("Wide affine binding check failed")
        lhs = variables[v]
        value = field_term(solver, rhs, variables)
        r["binding"] = {
            "premise_index": index,
            "variable": str(lhs),
            "rhs": str(value),
            "premise": str(P[index]),
            "width": len(poly),
            "checked": True,
        }

        P = [f.substitute(lhs, value) for f in P]
        G = [f.substitute(lhs, value) for f in G]
        factored = FactoredKeys(solver.prime())
        keys = {k for f in P if (k := factored.key(f)) is not None}
        for i, g in enumerate(G):
            if i in proven:
                continue
            k = factored.key(g)
            if k is not None and (not k or k in keys):
                proven.add(i)
                r["matches"].append(i)
        r["proved"] = len(proven)
        publish()
    details["seconds"] = time.monotonic() - start
    return P, G, proven
