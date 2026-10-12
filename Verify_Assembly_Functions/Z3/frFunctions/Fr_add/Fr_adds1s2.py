#!/usr/bin/env python3

"""
Verify equivalence between assembly function Fr_adds1s2 and finite field addition
Short format + Short format = Short or Long format
"""

import time
from z3 import *
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))
from asmCommands.tools import *
from asmCommands.ASMCommands import p256


def verify_Fr_adds1s2():
    """
    Verify Fr_adds1s2
    """

    a = BitVec('a', 32)
    b = BitVec('b', 32)
    f_a = BitVec('f_a', 256)
    f_b = BitVec('f_b', 256)


    p = p256


    r_1 = BitVec('r_1', 256)
    r_1_type = BitVec('r_1_type', 32)


    s = Solver()


    s.add(-2 ** 31 <= a, a <= 2 ** 31 - 1)
    s.add(-2 ** 31 <= b, b <= 2 ** 31 - 1)


    s.add(f_a == SignExt(224, a) % p)
    s.add(f_b == SignExt(224, b) % p)


    sum_ab = f_a + f_b


    sum_64 = SignExt(32, a) + SignExt(32, b)


    FF_constraints = If(And(sum_ab < p-2 ** 31, sum_ab > 2 ** 31 - 1),
                        And(r_1_type == 1, r_1 == sum_ab % p),
                        And(r_1_type == 0, r_1 == sum_ab % p))

    s.add(FF_constraints)


    result_64 = SignExt(32, a) + SignExt(32, b)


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


    result = s.check()
    return result


def comprehensive_Fr_adds1s2_verification():
    """
    Comprehensive verification of Fr_adds1s2
    """
    result = verify_Fr_adds1s2()
    return result == unsat


if __name__ == '__main__':
    start_time = time.time()
    all_passed = comprehensive_Fr_adds1s2_verification()
    end_time = time.time()

    print(f"\n=== Verifying Fr_adds1s2 ===", flush=True)
    print(f"Fr_adds1s2: {'✓ UNSAT' if all_passed else '✗ FAILED'}", flush=True)
    print(f'Total run time = {end_time - start_time}s')
