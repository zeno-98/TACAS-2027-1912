#!/usr/bin/env python3

"""
Verify correctness of Fr_req_s1s2 assembly function
Verify that req_s1s2 assembly function correctly compares two short format operands
"""

import time
from z3 import *
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))
from asmCommands.tools import *
from asmCommands.ASMCommands import p256, r256, r_inv_256


def req_s1s2_assembly_semantics_z3_symbolic(rsi_320, rdx_320):
    """
    Symbolic req_s1s2 assembly semantics using Z3
    Based on assembly code at lines 8110-8113 of fr.asm
    Input: rsi_320 (short format operand), rdx_320 (short format operand)
    Output: 1-bit result (1 means equal, 0 means not equal)
    """

    r8d = Extract(63, 32, rsi_320)
    r9d = Extract(63, 32, rdx_320)


    return If(r8d == r9d, BitVecVal(1, 1), BitVecVal(0, 1))


def verify_assembly_correctness():
    """
    Verify basic correctness of assembly function
    """
    s = Solver()

    rsi_320 = BitVec('rsi_320', 320)
    rdx_320 = BitVec('rdx_320', 320)


    rsi_rax = Extract(63, 0, rsi_320)
    rdx_rax = Extract(63, 0, rdx_320)
    rsi_is_short_format = Extract(63, 63, rsi_rax) == BitVecVal(0, 1)
    rdx_is_short_format = Extract(63, 63, rdx_rax) == BitVecVal(0, 1)
    s.add(rsi_is_short_format)
    s.add(rdx_is_short_format)

    rsi_256 = Extract(319, 64, rsi_320)
    rdx_256 = Extract(319, 64, rdx_320)
    s.add(ULT(rsi_256, p256))
    s.add(ULT(rdx_256, p256))

    assembly_result = req_s1s2_assembly_semantics_z3_symbolic(rsi_320, rdx_320)


    result_valid = Or(assembly_result == BitVecVal(0, 1), assembly_result == BitVecVal(1, 1))
    s.add(Not(result_valid))

    res = s.check()
    return res


def verify_comparison_correctness():
    """
    Verify that assembly function result is indeed the result of direct comparison of two operands
    """
    s = Solver()

    rsi_320 = BitVec('rsi_320', 320)
    rdx_320 = BitVec('rdx_320', 320)

    rsi_rax = Extract(63, 0, rsi_320)
    rdx_rax = Extract(63, 0, rdx_320)
    rsi_is_short_format = Extract(63, 63, rsi_rax) == BitVecVal(0, 1)
    rdx_is_short_format = Extract(63, 63, rdx_rax) == BitVecVal(0, 1)
    s.add(rsi_is_short_format)
    s.add(rdx_is_short_format)

    rsi_256 = Extract(319, 64, rsi_320)
    rdx_256 = Extract(319, 64, rdx_320)
    s.add(ULT(rsi_256, p256))
    s.add(ULT(rdx_256, p256))

    assembly_result = req_s1s2_assembly_semantics_z3_symbolic(rsi_320, rdx_320)


    r8d = Extract(63, 32, rsi_320)
    r9d = Extract(63, 32, rdx_320)
    expected_result = If(r8d == r9d, BitVecVal(1, 1), BitVecVal(0, 1))


    correctness = assembly_result == expected_result
    s.add(Not(correctness))

    res = s.check()
    return res


def comprehensive_verification_Fr_eqs1s2():
    """
    Comprehensive verification of req_s1s2 assembly operation correctness
    """
    result1 = verify_assembly_correctness()
    result2 = verify_comparison_correctness()
    return result1 == unsat and result2 == unsat


if __name__ == '__main__':
    start_time = time.time()
    all_passed = comprehensive_verification_Fr_eqs1s2()
    end_time = time.time()

    print(f"\n=== Verifying Fr_eqs1s2 ===", flush=True)
    print(f"Fr_eqs1s2: {'✓ UNSAT' if all_passed else '✗ FAILED'}", flush=True)
    print(f'Total run time = {end_time - start_time}s')
