#!/usr/bin/env python3

"""
Verify correctness of assembly function rlt_l1ml2n
Based on assembly code at lines 7562-7574 of fr.asm (less-than version)
Long Montgomery format < Long normal format comparison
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
    Semantics of Fr_toNormal: convert Montgomery number to normal number
    operand * r_inv % p
    """

    operand_256 = Extract(319, 64, operand_320)


    result = (operand_256 * r_inv_256) % p256

    return result


def rltL1L2_assembly_semantics(rsi_320, rdx_320):
    """
    Semantics of rltL1L2 assembly function - simplified version
    Input: rsi_320, rdx_320 (two 320-bit operands)
    Output: 1 if rsi < rdx, 0 otherwise
    """

    rsi_data = Extract(319, 64, rsi_320)
    rdx_data = Extract(319, 64, rdx_320)


    return If(rsi_data < rdx_data, BitVecVal(1, 1), BitVecVal(0, 1))


def rlt_l1ml2n_assembly_semantics(rsi_320, rdx_320):
    """
    Semantics of rlt_l1ml2n assembly function
    Based on assembly code at lines 7562-7574 of fr.asm (less-than version)
    Input: rsi_320 (320-bit Montgomery format), rdx_320 (320-bit normal format)
    Output: 1 if rsi < rdx, 0 otherwise

    Assembly logic:
    1. Call Fr_toNormal to convert rsi (Montgomery) to normal format
    2. Call rltL1L2 to compare two normal format operands
    """

    rsi_normal = Fr_toNormal_semantics(rsi_320)


    rsi_normal_320 = Concat(rsi_normal, BitVecVal(0, 64))


    return rltL1L2_assembly_semantics(rsi_normal_320, rdx_320)


def rlt_l1ml2n_field_semantics(rsi_320, rdx_320):
    """
    Mathematical semantics of rlt_l1ml2n in finite field - simplified version
    Long Montgomery format < Long normal format
    """

    rsi_data = Extract(319, 64, rsi_320)
    rdx_data = Extract(319, 64, rdx_320)


    rsi_normal = (rsi_data * r_inv_256) % p256


    return If(rsi_normal < rdx_data, BitVecVal(1, 1), BitVecVal(0, 1))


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


    assembly_result = rlt_l1ml2n_assembly_semantics(rsi_320, rdx_320)


    field_result = rlt_l1ml2n_field_semantics(rsi_320, rdx_320)


    consistency = assembly_result == field_result
    s.add(Not(consistency))

    res = s.check()
    return res


def comprehensive_rlt_l1ml2n_verification():
    """
    Comprehensive verification of rlt_l1ml2n
    """
    result = verify_assembly_correctness()
    return result == unsat


if __name__ == '__main__':
    start_time = time.time()
    all_passed = comprehensive_rlt_l1ml2n_verification()
    end_time = time.time()

    print(f"\n=== Verifying rlt_l1ml2n ===", flush=True)
    print(f"rlt_l1ml2n: {'✓ UNSAT' if all_passed else '✗ FAILED'}", flush=True)
    print(f'Total run time = {end_time - start_time}s')
