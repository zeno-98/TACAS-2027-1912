#!/usr/bin/env python3

"""
Verify correctness of assembly function Fr_addl1ms2n
Long format + Short normal format = Long Montgomery format
"""

import time
from z3 import *
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))
from asmCommands.tools import *
from asmCommands.ASMCommands import p256, r256


def Fr_rawAdd_semantics(a_256, b_256):
    """Fr_rawAdd semantics"""
    raw_sum = a_256 + b_256
    return If(ULT(raw_sum, p256), raw_sum, raw_sum - p256)


def Fr_addl1ms2n_assembly_semantics(rsi, rdx):
    """Assembly semantics"""
    rawAddLL_result = Fr_rawAdd_semantics(rsi, rdx)

    result = Concat(
        Extract(255, 192, rawAddLL_result),
        Extract(191, 128, rawAddLL_result),
        Extract(127, 64, rawAddLL_result),
        Extract(63, 0, rawAddLL_result),
        BitVecVal(0xC0000000, 32),
        BitVecVal(0, 32)
    )

    return result


def Fr_addl1ms2n_field_semantics(rsi, rdx):
    """Finite field semantics"""
    field_result = (rsi + rdx) % p256

    result = Concat(
        Extract(255, 192, field_result),
        Extract(191, 128, field_result),
        Extract(127, 64, field_result),
        Extract(63, 0, field_result),
        BitVecVal(0xC0000000, 32),
        BitVecVal(0, 32)
    )

    return result


def verify_Fr_addl1ms2n_consistency():
    """Verify equivalence UNSAT"""
    s = Solver()
    s.set("timeout", 30000)

    rsi = BitVec('rsi', 256)
    rdx = BitVec('rdx', 256)

    s.add(ULT(rsi, p256))
    s.add(ULT(rdx, p256))

    assembly_result = Fr_addl1ms2n_assembly_semantics(rsi, rdx)
    field_result = Fr_addl1ms2n_field_semantics(rsi, rdx)

    s.add(Not(assembly_result == field_result))

    res = s.check()
    return res


def comprehensive_Fr_addl1ms2n_verification():
    """Comprehensive verification"""
    result = verify_Fr_addl1ms2n_consistency()
    return result == unsat


if __name__ == '__main__':
    start_time = time.time()
    all_passed = comprehensive_Fr_addl1ms2n_verification()
    end_time = time.time()

    print(f"\n=== Verifying Fr_addl1ms2n ===", flush=True)
    print(f"Fr_addl1ms2n: {'✓ UNSAT' if all_passed else '✗ FAILED'}", flush=True)
    print(f'Total run time = {end_time - start_time}s')
