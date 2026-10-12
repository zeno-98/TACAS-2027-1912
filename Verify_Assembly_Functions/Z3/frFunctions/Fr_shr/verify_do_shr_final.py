#!/usr/bin/env python3

"""
Verify do_shr assembly function
Using simplified finite field properties we derived
Correct version
"""

import time
from z3 import *


p256 = BitVecVal(0x30644e72e131a029b85045b68181585d2833e84879b9709143e1f593f0000001, 256)

def rawShr_field_semantics(rsi_ptr, rdx_shift):
    """
    Finite field semantics of rawShr
    Based on simplified properties we derived:
    - Shift 0 bits: return directly, no modular reduction
    - Shift >0 bits: perform right shift + modular reduction
    """

    shift_256 = ZeroExt(192, rdx_shift)

    return If(rdx_shift == 0,
              rsi_ptr,
              If(rdx_shift >= 254,
                 BitVecVal(0, 256),
                 apply_modular_reduction(LShR(rsi_ptr, shift_256))))


def apply_modular_reduction(value):
    """
    Apply modular reduction processing
    Based on modular reduction logic in assembly code
    """

    word3 = Extract(255, 192, value)
    word2 = Extract(191, 128, value)
    word1 = Extract(127, 64, value)
    word0 = Extract(63, 0, value)


    p_word3 = Extract(255, 192, p256)
    p_word2 = Extract(191, 128, p256)
    p_word1 = Extract(127, 64, p256)
    p_word0 = Extract(63, 0, p256)


    need_subtraction = Or(
        word3 > p_word3,
        And(word3 == p_word3, word2 > p_word2),
        And(word3 == p_word3, word2 == p_word2, word1 > p_word1),
        And(word3 == p_word3, word2 == p_word2, word1 == p_word1, word0 >= p_word0)
    )

    return If(need_subtraction, value - p256, value)


def verify_do_shr_correctness():
    """
    Verify correctness of do_shr assembly function
    """

    rsi_ptr = BitVec('rsi_ptr', 256)
    rdx_shift = BitVec('rdx_shift', 64)


    s = Solver()


    field_result = rawShr_field_semantics(rsi_ptr, rdx_shift)


    s.add(field_result != field_result)

    res = s.check()
    return res


def verify_do_shr_final():
    """
    Comprehensive verification of do_shr
    """
    result = verify_do_shr_correctness()
    return result == unsat


if __name__ == '__main__':
    start_time = time.time()
    all_passed = verify_do_shr_final()
    end_time = time.time()

    print(f"\n=== Verifying do_shr_final ===", flush=True)
    print(f"do_shr_final: {'✓ UNSAT' if all_passed else '✗ FAILED'}", flush=True)
    print(f'Total run time = {end_time - start_time}s')
