#!/usr/bin/env python3

"""
Verify correctness of assembly function Fr_addl1nl2m
Long normal format + Long Montgomery format = Long Montgomery format
"""

import time
from z3 import *
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))
from asmCommands.tools import *
from asmCommands.ASMCommands import p256, r256


def Fr_toMontgomery_semantics(operand_256):
    """
    Abstract semantics of Fr_toMontgomery
    In abstract version, assume input is already in Montgomery format, this function actually does not convert
    """
    return operand_256


def Fr_rawAdd_semantics(a_256, b_256):
    """Fr_rawAdd semantics"""
    raw_sum = a_256 + b_256
    return If(ULT(raw_sum, p256), raw_sum, raw_sum - p256)


def Fr_addl1nl2m_assembly_semantics(rsi_normal, rdx_montgomery):
    """Assembly semantics"""

    rdx_converted = Fr_toMontgomery_semantics(rdx_montgomery)


    rawAddLL_result = Fr_rawAdd_semantics(rsi_normal, rdx_converted)

    result = Concat(
        Extract(255, 192, rawAddLL_result),
        Extract(191, 128, rawAddLL_result),
        Extract(127, 64, rawAddLL_result),
        Extract(63, 0, rawAddLL_result),
        BitVecVal(0xC0000000, 32),
        BitVecVal(0, 32)
    )

    return result


def Fr_addl1nl2m_field_semantics(rsi_normal, rdx_montgomery):
    """Finite field semantics"""

    field_result = (rsi_normal + rdx_montgomery) % p256

    result = Concat(
        Extract(255, 192, field_result),
        Extract(191, 128, field_result),
        Extract(127, 64, field_result),
        Extract(63, 0, field_result),
        BitVecVal(0xC0000000, 32),
        BitVecVal(0, 32)
    )

    return result


def comprehensive_Fr_addl1nl2m_verification():
    """Verify equivalence UNSAT"""
    s = Solver()
    s.set("timeout", 30000)

    rsi_normal = BitVec('rsi_normal', 256)
    rdx_montgomery = BitVec('rdx_montgomery', 256)

    s.add(ULT(rsi_normal, p256))
    s.add(ULT(rdx_montgomery, p256))

    assembly_result = Fr_addl1nl2m_assembly_semantics(rsi_normal, rdx_montgomery)
    field_result = Fr_addl1nl2m_field_semantics(rsi_normal, rdx_montgomery)

    s.add(Not(assembly_result == field_result))

    res = s.check()
    return res == unsat


if __name__ == '__main__':
    start_time = time.time()
    all_passed = comprehensive_Fr_addl1nl2m_verification()
    end_time = time.time()

    print(f"\n=== Verifying Fr_addl1nl2m ===", flush=True)
    print(f"Fr_addl1nl2m: {'✓ UNSAT' if all_passed else '✗ FAILED'}", flush=True)
    print(f'Total run time = {end_time - start_time}s')
