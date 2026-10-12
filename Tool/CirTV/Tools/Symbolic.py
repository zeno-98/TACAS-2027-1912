"""Explicit conversions and path-local formula collection for both modelers."""

from contextlib import contextmanager

from cvc5 import Kind, Term

from Tools.Errors import UnsupportedSyntaxError


def as_bool(value, solver):
    if isinstance(value, (bool, int)):
        return bool(value)
    if isinstance(value, Term):
        if value.isBooleanValue():
            return value.getBooleanValue()
        if value.getSort().isBoolean():
            return value
        if value.getSort().isFiniteField():
            return solver.mkBool_Not(solver.mkFFTerm_Eq(value, solver.FF_zero()))
    raise UnsupportedSyntaxError(
        f"Expected a concrete or symbolic condition, got {type(value).__name__}"
    )


def as_field(value, solver):
    if isinstance(value, (int, bool)):
        return solver.FF_number(int(value))
    if isinstance(value, Term):
        if value.getSort().isBoolean():
            return solver.mkTerm(Kind.ITE, value, solver.FF_one(), solver.FF_zero())
        if value.getSort().isFiniteField():
            return value
    raise UnsupportedSyntaxError(f"Expected a field value, got {type(value).__name__}")


def select_value(cond, yes, no, solver):
    if isinstance(cond, bool):
        return yes if cond else no
    if isinstance(yes, list) and isinstance(no, list) and len(yes) == len(no):
        return [select_value(cond, a, b, solver) for a, b in zip(yes, no)]
    return solver.mkTerm(Kind.ITE, cond, as_field(yes, solver), as_field(no, solver))


@contextmanager
def guarded_terms(terms, cond, solver):
    """Guard *all* formulas emitted by a branch, including nested side conditions."""
    start = len(terms)
    try:
        yield
    except BaseException:
        del terms[start:]
        raise
    else:
        local = terms[start:]
        del terms[start:]
        if local:
            terms.append(solver.mkTerm(Kind.IMPLIES, cond, solver.associativeForm(local)))


def conditional_value(cond, yes, no, terms, solver):
    cond = as_bool(cond, solver)
    if isinstance(cond, bool):
        return yes() if cond else no()
    with guarded_terms(terms, cond, solver):
        true_value = yes()
    with guarded_terms(terms, solver.mkBool_Not(cond), solver):
        false_value = no()
    return select_value(cond, true_value, false_value, solver)


def concrete_condition(value, solver, context):
    value = as_bool(value, solver)
    if not isinstance(value, bool):
        raise UnsupportedSyntaxError(f"Symbolic {context} is not supported")
    return value
