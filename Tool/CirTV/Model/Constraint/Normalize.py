"""Experimental premise-derived alias substitution before SMT.

If P entails all bindings used by sigma, UNSAT(sigma(P and not G))
proves P => G. A SAT result requires confirmation against the original query.
Do not import bindings from the opposite verification direction.
"""

from cvc5 import Kind


def normalize_query(solver, keys, premises, goals):
    """Use an already prepared ContextPolynomialKeys for precisely these premises."""
    representatives = {index: term for term, index in keys.variables.items()}
    source, target = [], []
    for term, index in keys.variables.items():
        root = keys.find(index)
        replacement = (
            solver.FF_number(keys.constants[root])
            if root in keys.constants
            else representatives[root]
        )
        if term != replacement:
            source.append(term)
            target.append(replacement)

    def rewrite(formula):
        key = keys.key(formula)
        if key is None:
            return formula.substitute(source, target) if source else formula
        if not key:
            return solver.Boolean_True()
        summands = []
        for monomial, coefficient in key:
            factors = [representatives[index] for index in monomial]
            if coefficient != 1 or not factors:
                factors.insert(0, solver.FF_number(coefficient))
            summands.append(
                factors[0] if len(factors) == 1 else solver.mkTerm(Kind.FINITE_FIELD_MULT, *factors)
            )
        lhs = summands[0] if len(summands) == 1 else solver.mkTerm(Kind.FINITE_FIELD_ADD, *summands)
        return solver.mkFFTerm_Eq(lhs, solver.FF_zero())


    for formula in list(premises) + list(goals):
        keys.key(formula)
    representatives.update({index: term for term, index in keys.variables.items()})
    rewritten_premises = list(dict.fromkeys(rewrite(f) for f in premises))
    rewritten_premises = [f for f in rewritten_premises if f != solver.Boolean_True()]
    rewritten_goals = [rewrite(f) for f in goals]
    return (
        rewritten_premises,
        rewritten_goals,
        {
            "substituted_variables": len(source),
            "normalized_premise_count": len(rewritten_premises),
            "original_premise_count": len(premises),
        },
    )
