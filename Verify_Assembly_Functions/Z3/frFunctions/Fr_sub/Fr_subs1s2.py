import time
from z3 import *


def comprehensive_Fr_subs1s2_verification():
    """
    Verify Fr_subs1s2: short format - short format subtraction
    Checks overflow handling and finite field semantics
    """

    a = BitVec('a', 32)
    b = BitVec('b', 32)
    f_a = BitVec('f_a', 256)
    f_b = BitVec('f_b', 256)


    p = BitVecVal(0x30644e72e131a029b85045b68181585d2833e84879b9709143e1f593f0000001, 256)


    r_1 = BitVec('r_1', 256)
    r_1_type = BitVec('r_1_type', 32)


    s = Solver()


    s.add(-2 ** 31 <= a, a <= 2 ** 31 - 1)
    s.add(-2 ** 31 <= b, b <= 2 ** 31 - 1)


    s.add(f_a == SignExt(224, a) % p)
    s.add(f_b == SignExt(224, b) % p)


    sub_ab = f_a - f_b


    sub_64 = SignExt(32, a) - SignExt(32, b)


    FF_constraints = If(Or(sub_64 < -2 ** 31, sub_64 > 2 ** 31 - 1),
                        And(r_1_type == 1, r_1 == sub_ab % p),
                        And(r_1_type == 0, r_1 == sub_ab % p))

    s.add(FF_constraints)


    result_64 = SignExt(32, a) - SignExt(32, b)


    r_2 = BitVec('r_2', 256)


    overflow_upper = result_64 > BitVecVal(2 ** 31 - 1, 64)
    overflow_lower = result_64 < BitVecVal(-2 ** 31, 64)

    Fr_constraints = If(overflow_upper,
                        r_2 == ZeroExt(192, result_64),
                        If(overflow_lower,
                           r_2 == SignExt(192, result_64) + p,
                           r_2 == SignExt(192, result_64)))

    s.add(Fr_constraints)


    target = And((SignExt(224, a) % p == f_a), (SignExt(224, b) % p == f_b), r_1 == r_2 % p)


    term = And(FF_constraints, Fr_constraints, Not(target))

    s.add(term)


    res = s.check()
    return res


if __name__ == '__main__':
    start_time = time.time()
    result = comprehensive_Fr_subs1s2_verification()
    end_time = time.time()

    print(f"\n=== Verifying Fr_subs1s2 ===", flush=True)
    print(f"Fr_subs1s2: {'✓ UNSAT' if result == unsat else f'✗ {result}'}", flush=True)
    print(f'Total run time = {end_time - start_time}s')
