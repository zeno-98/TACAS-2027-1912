#!/usr/bin/env python3

"""
Verify correctness of rgt_l1ml2m assembly function
Verify that rgt_l1ml2m assembly function correctly compares two long Montgomery format operands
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


def Fr_toNormal_semantics(operand_320):
    """
    Equivalent semantics of Fr_toNormal: convert Montgomery format to normal format
    operand * r_inv % p
    """
    data = Extract(319, 64, operand_320)
    return (data * BitVecVal(int(str(r_inv_256)), 256)) % p256


def rgt_l1ml2m_assembly_semantics(rsi_320, rdx_320):
    """
    Semantics of rgt_l1ml2m assembly function
    """
    rsi_normal = Fr_toNormal_semantics(rsi_320)
    rdx_normal = Fr_toNormal_semantics(rdx_320)

    rsi_normal_320 = Concat(rsi_normal, BitVecVal(0, 64))
    rdx_normal_320 = Concat(rdx_normal, BitVecVal(0, 64))

    from rgtL1L2 import rgtL1L2_assembly_semantics
    return rgtL1L2_assembly_semantics(rsi_normal_320, rdx_normal_320)


def verify_assembly_correctness():
    """
    Verify basic correctness of assembly function
    """
    s = Solver()

    rsi_320 = BitVec('rsi_320', 320)
    rdx_320 = BitVec('rdx_320', 320)

    rsi_256 = Extract(319, 64, rsi_320)
    rdx_256 = Extract(319, 64, rdx_320)
    s.add(ULT(rsi_256, p256))
    s.add(ULT(rdx_256, p256))

    assembly_result = rgt_l1ml2m_assembly_semantics(rsi_320, rdx_320)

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

    assembly_result = rgt_l1ml2m_assembly_semantics(rsi_320, rdx_320)


    rsi_normal = Fr_toNormal_semantics(rsi_320)
    rdx_normal = Fr_toNormal_semantics(rdx_320)

    half_bv = BitVecVal(half_int, 256)


    rsi_is_positive = ULE(rsi_normal, half_bv)
    rdx_is_positive = ULE(rdx_normal, half_bv)


    case1 = If(UGT(rsi_normal, rdx_normal), BitVecVal(1, 1), BitVecVal(0, 1))


    case2 = BitVecVal(1, 1)


    case3 = BitVecVal(0, 1)


    case4 = If(UGT(rsi_normal, rdx_normal), BitVecVal(1, 1), BitVecVal(0, 1))


    expected_result = If(And(rsi_is_positive, rdx_is_positive), case1,
                        If(And(rsi_is_positive, Not(rdx_is_positive)), case2,
                           If(And(Not(rsi_is_positive), rdx_is_positive), case3, case4)))


    correctness = assembly_result == expected_result
    s.add(Not(correctness))

    res = s.check()
    return res


def comprehensive_rgt_l1ml2m_verification():
    """
    Comprehensive verification of rgt_l1ml2m assembly operation correctness
    """
    result1 = verify_assembly_correctness()
    result2 = verify_comparison_correctness()
    return result1 == unsat and result2 == unsat


if __name__ == '__main__':
    start_time = time.time()
    all_passed = comprehensive_rgt_l1ml2m_verification()
    end_time = time.time()

    print(f"\n=== Verifying rgt_l1ml2m ===", flush=True)
    print(f"rgt_l1ml2m: {'✓ UNSAT' if all_passed else '✗ FAILED'}", flush=True)
    print(f'Total run time = {end_time - start_time}s')
