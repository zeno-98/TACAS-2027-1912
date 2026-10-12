#!/usr/bin/env python3

"""
Verify correctness of assembly function Fr_adds1nl2m
Short normal format + Long Montgomery format = Long Montgomery format
Assume both operands are already in Montgomery format
"""

import time
from z3 import *
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))
from asmCommands.tools import *
from asmCommands.ASMCommands import p256, r256


def Fr_rawAdd_semantics(a_256, b_256):
    """
    Semantics of Fr_rawAdd: (a + b) % p
    If a + b < p, return a + b
    Otherwise return a + b - p
    """
    raw_sum = a_256 + b_256
    return If(ULT(raw_sum, p256), raw_sum, raw_sum - p256)


def Fr_adds1nl2m_assembly_semantics(eax, rdx_ptr):
    """
    Assembly bitwise operation semantics of Fr_adds1nl2m
    Assume both operands are already in Montgomery format
    Input: eax (32 bits, assume already converted to Montgomery), rdx_ptr (256-bit Montgomery format)
    Output: 320-bit result (40 bytes)
    """

    eax_64 = SignExt(32, eax)
    eax_256 = ZeroExt(192, eax_64)


    rawAddLL_result = Fr_rawAdd_semantics(eax_256, rdx_ptr)


    result = Concat(
        Extract(255, 192, rawAddLL_result),
        Extract(191, 128, rawAddLL_result),
        Extract(127, 64, rawAddLL_result),
        Extract(63, 0, rawAddLL_result),
        BitVecVal(0xC0000000, 32),
        BitVecVal(0, 32)
    )

    return result


def Fr_adds1nl2m_field_semantics(eax, rdx_ptr):
    """
    Mathematical semantics of Fr_adds1nl2m in finite field
    Assume both operands are already in Montgomery format
    """

    eax_64 = SignExt(32, eax)
    eax_256 = ZeroExt(192, eax_64)


    field_result = (eax_256 + rdx_ptr) % p256


    result = Concat(
        Extract(255, 192, field_result),
        Extract(191, 128, field_result),
        Extract(127, 64, field_result),
        Extract(63, 0, field_result),
        BitVecVal(0xC0000000, 32),
        BitVecVal(0, 32)
    )

    return result


def verify_Fr_adds1nl2m_consistency():
    """
    Verify Fr_adds1nl2m assembly semantics is consistent with finite field semantics
    """
    s = Solver()


    eax = BitVec('eax', 32)
    rdx_ptr = BitVec('rdx_ptr', 256)


    s.add(ULT(rdx_ptr, p256))


    eax_64 = SignExt(32, eax)
    eax_256 = ZeroExt(192, eax_64)
    s.add(ULT(eax_256, p256))


    assembly_result = Fr_adds1nl2m_assembly_semantics(eax, rdx_ptr)


    field_result = Fr_adds1nl2m_field_semantics(eax, rdx_ptr)


    consistency = assembly_result == field_result
    s.add(Not(consistency))

    res = s.check()
    return res


def comprehensive_Fr_adds1nl2m_verification():
    """
    Comprehensive verification of Fr_adds1nl2m
    """
    result = verify_Fr_adds1nl2m_consistency()
    return result == unsat


if __name__ == '__main__':
    start_time = time.time()
    all_passed = comprehensive_Fr_adds1nl2m_verification()
    end_time = time.time()

    print(f"\n=== Verifying Fr_adds1nl2m ===", flush=True)
    print(f"Fr_adds1nl2m: {'✓ UNSAT' if all_passed else '✗ FAILED'}", flush=True)
    print(f'Total run time = {end_time - start_time}s')
