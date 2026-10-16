import time

from Basis.FrElement import CircuitConstants
from Basis.FrFunctionsBV import *
from Cases.Case import Case

P = 0x30644E72E131A029B85045B68181585D2833E84879B9709143E1F593F0000001
R = 0x0E0A77C19A07DF2F666EA36F7879462E36FC76959F60CD29AC96341C4FFFFFFB


def _constant(value):
    value %= P
    if value == 0:
        return CircuitConstants(0, 0, FrElement.Fr_SHORT)
    return CircuitConstants(value, (value * R) % P, FrElement.Fr_SHORTMONTGOMERY)


def _field_range(value):
    return And(value >= 0, value < P)


def _report(solver):
    start = time.time()
    result = solver.check()
    elapsed = time.time() - start
    print(f"Computation Equivalence Checking Time: {elapsed:.4f} s")
    if result == unsat:
        print("PASS (UNSAT)")
    elif result == sat:
        print("FAIL (SAT): found counterexample model:")
        print(solver.model())
    else:
        print(f"UNKNOWN: {result}")
    return result, elapsed


class _ComputationOnlyCase(Case):
    def constraint_Check(self):
        print("SKIPPED: computation equivalence only")


def _iszero_target(solver, prefix, input_value):
    """Construct the IsZero target model."""
    inv = Int(f"{prefix}_inv")
    neg = Int(f"{prefix}_neg")
    solver.add(_field_range(inv), _field_range(neg))
    solver.add(If(input_value == 0, inv == 0, (input_value * inv) % P == 1))
    solver.add(neg == (-input_value) % P)

    f_inv = FrElement(f"{prefix}_F_inv")
    f_neg = FrElement(f"{prefix}_F_neg")
    solver.add(f_inv.equals_int_constraint(inv))
    solver.add(f_neg.equals_int_constraint(neg))

    product = FrElement(f"{prefix}_product")
    summed = FrElement(f"{prefix}_summed")
    output = FrElement(f"{prefix}_output")
    solver.add(fr_mul_constraint(product, f_neg, f_inv))
    solver.add(fr_add_constraint(summed, product, _constant(1)))
    solver.add(fr_copy_constraint(output, summed))
    return output
