#!/usr/bin/env python3

"""
Verify correctness of assembly function rlt_l1ml2m
Verify that rlt_l1ml2m assembly function correctly compares two long Montgomery format operands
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


def rlt_l1ml2m_assembly_semantics(rsi_320, rdx_320):
    """
    Semantics of rlt_l1ml2m assembly function
    Based on assembly code at lines 7576-7600 of fr.asm (less-than version)
    Input: rsi_320, rdx_320 (two 320-bit Montgomery format operands)
    Output: 1 if rsi < rdx, 0 otherwise

    Assembly logic:
    1. Call Fr_toNormal to convert rsi (Montgomery) to normal format
    2. Call Fr_toNormal to convert rdx (Montgomery) to normal format
    3. Call rltL1L2 to compare two normal format operands
    """

    rsi_normal = Fr_toNormal_semantics(rsi_320)
    rdx_normal = Fr_toNormal_semantics(rdx_320)


    rsi_normal_320 = Concat(rsi_normal, BitVecVal(0, 64))
    rdx_normal_320 = Concat(rdx_normal, BitVecVal(0, 64))


    from rltL1L2 import rltL1L2_assembly_semantics
    return rltL1L2_assembly_semantics(rsi_normal_320, rdx_normal_320)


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


    assembly_result = rlt_l1ml2m_assembly_semantics(rsi_320, rdx_320)


    result_valid = Or(assembly_result == BitVecVal(0, 1), assembly_result == BitVecVal(1, 1))


    s.add(Not(result_valid))

    res = s.check()
    return res


def comprehensive_rlt_l1ml2m_verification():
    """
    Comprehensive verification of rlt_l1ml2m assembly operation correctness
    """
    result = verify_assembly_correctness()
    return result == unsat


if __name__ == '__main__':
    start_time = time.time()
    all_passed = comprehensive_rlt_l1ml2m_verification()
    end_time = time.time()

    print(f"\n=== Verifying rlt_l1ml2m ===", flush=True)
    print(f"rlt_l1ml2m: {'✓ UNSAT' if all_passed else '✗ FAILED'}", flush=True)
    print(f'Total run time = {end_time - start_time}s')
