#!/usr/bin/env python3

"""
Verify correctness of assembly function Fr_adds1l2n
Short format + Long normal format = Long normal format
"""

import time
from z3 import *
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))
from asmCommands.tools import *
from asmCommands.ASMCommands import p256


def Fr_adds1l2n_assembly_semantics(eax, rdx_ptr):
    """
    Assembly bitwise operation semantics of Fr_adds1l2n
    Input: eax (32-bit short integer), rdx_ptr (pointer to long integer, we extract its 256-bit data)
    Output: 320-bit result (40 bytes)
    """

    rsi = rdx_ptr


    rdx_64 = SignExt(32, eax)


    rdx_256 = ZeroExt(192, rdx_64)
    raw_sum = rsi + rdx_256


    lt = ULT(raw_sum, p256)
    field_result = If(lt, raw_sum, raw_sum - p256)


    result = Concat(
        Extract(255, 192, field_result),
        Extract(191, 128, field_result),
        Extract(127, 64, field_result),
        Extract(63, 0, field_result),
        BitVecVal(0x80000000, 32),
        BitVecVal(0, 32)
    )

    return result


def Fr_adds1l2n_field_semantics(eax, rdx_ptr):
    """
    Mathematical semantics of Fr_adds1l2n in finite field
    Short integer + Long normal format = (eax + rdx_ptr) mod p
    """

    eax_64 = SignExt(32, eax)
    eax_256 = ZeroExt(192, eax_64)


    field_result = (rdx_ptr + eax_256) % p256


    result = Concat(
        Extract(255, 192, field_result),
        Extract(191, 128, field_result),
        Extract(127, 64, field_result),
        Extract(63, 0, field_result),
        BitVecVal(0x80000000, 32),
        BitVecVal(0, 32)
    )

    return result


def verify_Fr_adds1l2n_consistency():
    """
    Verify Fr_adds1l2n assembly semantics is consistent with finite field semantics
    """
    s = Solver()


    eax = BitVec('eax', 32)
    rdx_ptr = BitVec('rdx_ptr', 256)


    s.add(ULT(rdx_ptr, p256))


    assembly_result = Fr_adds1l2n_assembly_semantics(eax, rdx_ptr)


    field_result = Fr_adds1l2n_field_semantics(eax, rdx_ptr)


    consistency = assembly_result == field_result
    s.add(Not(consistency))

    res = s.check()
    return res


def comprehensive_Fr_adds1l2n_verification():
    """
    Comprehensive verification of Fr_adds1l2n
    """
    result = verify_Fr_adds1l2n_consistency()
    return result == unsat


if __name__ == '__main__':
    start_time = time.time()
    all_passed = comprehensive_Fr_adds1l2n_verification()
    end_time = time.time()

    print(f"\n=== Verifying Fr_adds1l2n ===", flush=True)
    print(f"Fr_adds1l2n: {'✓ UNSAT' if all_passed else '✗ FAILED'}", flush=True)
    print(f'Total run time = {end_time - start_time}s')
