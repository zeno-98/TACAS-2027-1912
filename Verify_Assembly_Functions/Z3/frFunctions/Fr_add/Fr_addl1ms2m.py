#!/usr/bin/env python3

"""
Verify correctness of assembly function Fr_addl1ms2m
Long format + Short Montgomery format = Long Montgomery format
"""

import time
from z3 import *
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))
from asmCommands.tools import *
from asmCommands.ASMCommands import p256


def Fr_addl1ms2m_assembly_semantics(rsi, rdx):
    """
    Assembly bitwise operation semantics of Fr_addl1ms2m
    Input: rsi (256-bit long format), rdx (256-bit operand)
    Output: 320-bit result (40 bytes)
    """


    raw_sum = rsi + rdx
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


def Fr_addl1ms2m_field_semantics(rsi, rdx):
    """
    Mathematical semantics of Fr_addl1ms2m in finite field
    Direct finite field operation: (rsi + rdx) mod p
    """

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


def verify_Fr_addl1ms2m_consistency():
    """
    Verify Fr_addl1ms2m assembly semantics is consistent with finite field semantics
    """
    s = Solver()


    rsi = BitVec('rsi', 256)
    rdx = BitVec('rdx', 256)


    s.add(ULT(rsi, p256))
    s.add(ULT(rdx, p256))


    assembly_result = Fr_addl1ms2m_assembly_semantics(rsi, rdx)


    field_result = Fr_addl1ms2m_field_semantics(rsi, rdx)


    asm_calc = Extract(319, 64, assembly_result)
    field_calc = Extract(319, 64, field_result)


    consistency = asm_calc == field_calc
    s.add(Not(consistency))

    res = s.check()
    return res


def comprehensive_Fr_addl1ms2m_verification():
    """
    Comprehensive verification of Fr_addl1ms2m
    """
    result = verify_Fr_addl1ms2m_consistency()
    return result == unsat


if __name__ == '__main__':
    start_time = time.time()
    all_passed = comprehensive_Fr_addl1ms2m_verification()
    end_time = time.time()

    print(f"\n=== Verifying Fr_addl1ms2m ===", flush=True)
    print(f"Fr_addl1ms2m: {'✓ UNSAT' if all_passed else '✗ FAILED'}", flush=True)
    print(f'Total run time = {end_time - start_time}s')
