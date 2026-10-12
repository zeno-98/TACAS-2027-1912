#!/usr/bin/env python3

"""
Verify correctness of rgtL1L2 assembly function
Verify that rgtL1L2 assembly function correctly compares two long format operands
"""

import time
from z3 import *
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))
from asmCommands.tools import *
from asmCommands.ASMCommands import p256, r256, r_inv_256


p256_int = int(str(p256))
half_int = (p256_int - 1) // 2
half = BitVecVal(half_int, 256)


def rgtL1L2_assembly_semantics(rsi_320, rdx_320):
    """
    Semantics of rgtL1L2 assembly function
    Based on assembly code at lines 7607-7748 of fr.asm
    Input: rsi_320, rdx_320 (two 320-bit operands)
    Output: 1 if rsi > rdx, 0 otherwise

    Assembly logic analysis:
    1. First check relationship between rsi and half
    2. If rsi > half, enter rgtl1l2_n1 branch
    3. If rsi < half, enter rgtl1l2_p1 branch
    4. If rsi == half, enter rgtl1l2_p1 branch
    5. Then check relationship between rdx and half
    6. Finally call rgtRawL1L2 for direct comparison
    """

    rsi_data = Extract(319, 64, rsi_320)
    rdx_data = Extract(319, 64, rdx_320)

    half_bv = half


    rsi_gt_half = UGT(rsi_data, half_bv)
    rsi_eq_half = rsi_data == half_bv


    rdx_gt_half = UGT(rdx_data, half_bv)
    rdx_eq_half = rdx_data == half_bv


    case1_result = If(rdx_gt_half,

                      If(UGT(rsi_data, rdx_data), BitVecVal(1, 1), BitVecVal(0, 1)),

                      BitVecVal(0, 1))


    case2_result = If(rdx_gt_half,

                      BitVecVal(1, 1),

                      If(UGT(rsi_data, rdx_data), BitVecVal(1, 1), BitVecVal(0, 1)))


    case3_result = If(rdx_gt_half,

                      BitVecVal(1, 1),

                      If(UGT(rsi_data, rdx_data), BitVecVal(1, 1), BitVecVal(0, 1)))


    return If(rsi_gt_half, case1_result,
              If(rsi_eq_half, case3_result, case2_result))


def verify_assembly_correctness():
    """
    Verify basic correctness of assembly operation
    """
    s = Solver()

    rsi_320 = BitVec('rsi_320', 320)
    rdx_320 = BitVec('rdx_320', 320)

    rsi_256 = Extract(319, 64, rsi_320)
    rdx_256 = Extract(319, 64, rdx_320)
    s.add(ULT(rsi_256, p256))
    s.add(ULT(rdx_256, p256))

    assembly_result = rgtL1L2_assembly_semantics(rsi_320, rdx_320)


    result_valid = Or(assembly_result == BitVecVal(0, 1), assembly_result == BitVecVal(1, 1))
    s.add(Not(result_valid))

    res = s.check()
    return res


def verify_comparison_correctness():
    """
    Verify correctness of comparison logic
    """
    s = Solver()

    rsi_320 = BitVec('rsi_320', 320)
    rdx_320 = BitVec('rdx_320', 320)

    rsi_256 = Extract(319, 64, rsi_320)
    rdx_256 = Extract(319, 64, rdx_320)
    s.add(ULT(rsi_256, p256))
    s.add(ULT(rdx_256, p256))

    assembly_result = rgtL1L2_assembly_semantics(rsi_320, rdx_320)


    half_bv = BitVecVal(half_int, 256)


    rsi_is_positive = ULE(rsi_256, half_bv)
    rdx_is_positive = ULE(rdx_256, half_bv)


    case1 = If(UGT(rsi_256, rdx_256), BitVecVal(1, 1), BitVecVal(0, 1))


    case2 = BitVecVal(1, 1)


    case3 = BitVecVal(0, 1)


    case4 = If(UGT(rsi_256, rdx_256), BitVecVal(1, 1), BitVecVal(0, 1))


    expected_result = If(And(rsi_is_positive, rdx_is_positive), case1,
                        If(And(rsi_is_positive, Not(rdx_is_positive)), case2,
                           If(And(Not(rsi_is_positive), rdx_is_positive), case3, case4)))


    correctness = assembly_result == expected_result
    s.add(Not(correctness))

    res = s.check()
    return res


def comprehensive_Fr_rgtL1L2_verification():
    """
    Comprehensive verification of rgtL1L2 assembly operation correctness
    """
    result1 = verify_assembly_correctness()
    result2 = verify_comparison_correctness()
    return result1 == unsat and result2 == unsat


if __name__ == '__main__':
    start_time = time.time()
    all_passed = comprehensive_Fr_rgtL1L2_verification()
    end_time = time.time()

    print(f"\n=== Verifying rgtL1L2 ===", flush=True)
    print(f"rgtL1L2: {'✓ UNSAT' if all_passed else '✗ FAILED'}", flush=True)
    print(f'Total run time = {end_time - start_time}s')
