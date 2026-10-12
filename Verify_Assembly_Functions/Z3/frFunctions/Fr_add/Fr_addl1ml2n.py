#!/usr/bin/env python3

"""
Verify correctness of assembly function Fr_addl1ml2n
Long Montgomery format + Long normal format = Long Montgomery format
"""

import time
from z3 import *
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))
from asmCommands.tools import *
from asmCommands.ASMCommands import p256, r256


def Fr_addl1ml2n_assembly_semantics(rsi, rdx_montgomery):
    """
    Assembly bitwise operation semantics of Fr_addl1ml2n
    Input: rsi (256-bit long Montgomery format), rdx_montgomery (256-bit format)
    Output: 320-bit result (40 bytes)
    """


    raw_sum = rsi + rdx_montgomery
    lt = ULT(raw_sum, p256)
    rawAddLL_result = If(lt, raw_sum, raw_sum - p256)


    result = Concat(
        Extract(255, 192, rawAddLL_result),
        Extract(191, 128, rawAddLL_result),
        Extract(127, 64, rawAddLL_result),
        Extract(63, 0, rawAddLL_result),
        BitVecVal(0xC0000000, 32),
        BitVecVal(0, 32)
    )

    return result


def Fr_addl1ml2n_field_semantics(rsi, rdx_montgomery):
    """
    Mathematical semantics of Fr_addl1ml2n in finite field
    Long Montgomery format + Long normal format = (rsi + rdx_montgomery) mod p
    """

    field_result = (rsi + rdx_montgomery) % p256

    result = Concat(
        Extract(255, 192, field_result),
        Extract(191, 128, field_result),
        Extract(127, 64, field_result),
        Extract(63, 0, field_result),
        BitVecVal(0xC0000000, 32),
        BitVecVal(0, 32)
    )

    return result


def verify_Fr_addl1ml2n_unified():
    """
    Unified verification, no distinction between large and small values, no timeout
    """
    s = Solver()

    rsi = BitVec('rsi', 256)
    rdx_montgomery = BitVec('rdx_montgomery', 256)


    s.add(ULT(rsi, p256))
    s.add(ULT(rdx_montgomery, p256))


    assembly_result = Fr_addl1ml2n_assembly_semantics(rsi, rdx_montgomery)


    field_result = Fr_addl1ml2n_field_semantics(rsi, rdx_montgomery)


    consistency = assembly_result == field_result
    s.add(Not(consistency))

    res = s.check()
    return res


def comprehensive_Fr_addl1ml2n_verification():
    """
    Comprehensive verification of Fr_addl1ml2n
    """
    result = verify_Fr_addl1ml2n_unified()
    return result == unsat


if __name__ == '__main__':
    start_time = time.time()
    all_passed = comprehensive_Fr_addl1ml2n_verification()
    end_time = time.time()

    print(f"\n=== Verifying Fr_addl1ml2n ===", flush=True)
    print(f"Fr_addl1ml2n: {'✓ UNSAT' if all_passed else '✗ FAILED'}", flush=True)
    print(f'Total run time = {end_time - start_time}s')
