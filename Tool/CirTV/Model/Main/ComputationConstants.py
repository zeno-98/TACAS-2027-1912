"""Finalize one computation model after all component connections are known.

Only unconditional definitions in this model supply constants. No source/target
equalities, proved cuts, constraint relations, or solver answers are consulted.
"""

from collections import defaultdict, deque

from cvc5 import Kind


def finalize_computation_constants(solver, formulas):
    formulas = list(formulas)
    children, parents, bindings, order = {}, defaultdict(set), defaultdict(set), []

    def variable(t):
        return t.getKind() == Kind.CONSTANT and t.getSort().isFiniteField()

    def literal(t):
        return t.isFiniteFieldValue() or t.isBooleanValue()


    for formula in formulas:
        if formula.getKind() == Kind.EQUAL and variable(formula[0]):
            bindings[formula[1]].add(formula[0])
        todo = [(formula, False)]
        while todo:
            term, done = todo.pop()
            if term in children:
                continue
            if not done:
                todo.append((term, True))
                todo.extend((c, False) for c in term if c not in children)
                continue
            args = tuple(term)
            children[term] = args
            order.append(term)

            for arg in args[1:] if term.getKind() == Kind.APPLY_UF else args:
                parents[arg].add(term)

    values = {t: t for t in order if literal(t)}
    pending = deque(values)
    remaining = {}
    for t, args in children.items():
        args = args[1:] if t.getKind() == Kind.APPLY_UF else args
        remaining[t] = len(set(args))

    def remember(term, value):
        if term in values:
            return values[term] == value
        values[term] = value
        pending.append(term)
        return True

    while pending:
        term = pending.popleft()
        for lhs in bindings[term]:
            if not remember(lhs, values[term]):


                return formulas
        for parent in parents[term]:
            remaining[parent] -= 1
            if remaining[parent] or parent in values:
                continue
            args = children[parent]
            if parent.getKind() == Kind.APPLY_UF:
                args = (args[0],) + tuple(values[a] for a in args[1:])
            else:
                args = tuple(values[a] for a in args)
            rebuilt = solver.mkTerm(parent.getOp(), *args)
            value = solver.simplify(solver.fold_ground_bit_term(rebuilt))
            if literal(value):
                remember(parent, value)

    rewritten = {}
    for term in order:
        if term in values:
            rewritten[term] = values[term]
            continue
        args = children[term]
        new = tuple(rewritten[a] for a in args)
        if new == args:
            rewritten[term] = term
        else:
            rebuilt = solver.mkTerm(term.getOp(), *new)
            rewritten[term] = solver.simplify(solver.fold_ground_bit_term(rebuilt))

    result = []
    for formula in formulas:
        if formula.getKind() == Kind.EQUAL and variable(formula[0]):


            result.append(solver.mkFFTerm_Eq(formula[0], rewritten[formula[1]]))
        else:
            result.append(rewritten[formula])
    return result
