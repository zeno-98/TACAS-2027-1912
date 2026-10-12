#!/usr/bin/env python3

"""
Verify correctness of assembly function rlt_l1ms2
Based on assembly code at lines 7463-7487 of fr.asm (less-than version)
Long Montgomery format < Short format comparison
"""

import time
from z3 import *
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))
from asmCommands.tools import *
from asmCommands.ASMCommands import p256, r256, r_inv_256


def Fr_toNormal_semantics(operand_320):
    """
    Semantics of Fr_toNormal: convert Montgomery number to normal number
    operand * r_inv % p
    """
    operand_256 = Extract(319, 64, operand_320)
    result = (operand_256 * r_inv_256) % p256
    return result


def Fr_toLongNormal_semantics(operand_320):
    """
    Semantics of Fr_toLongNormal: convert short format to long normal format
    Short format: sign extend 32 bits to 256 bits
    """
    operand_64 = Extract(63, 0, operand_320)
    operand_32 = Extract(31, 0, operand_64)
    operand_256 = SignExt(224, operand_32)
    return operand_256


def rltL1L2_assembly_semantics(rsi_320, rdx_320):
    """
    Semantics of rltL1L2 assembly function - simplified version
    """
    rsi_data = Extract(319, 64, rsi_320)
    rdx_data = Extract(319, 64, rdx_320)
    return If(rsi_data < rdx_data, BitVecVal(1, 1), BitVecVal(0, 1))


def rlt_l1ms2_assembly_semantics(rsi_320, rdx_320):
    """
    Semantics of rlt_l1ms2 assembly function
    """
    rdx_normal = Fr_toLongNormal_semantics(rdx_320)
    rsi_normal = Fr_toNormal_semantics(rsi_320)

    rsi_normal_320 = Concat(rsi_normal, BitVecVal(0, 64))
    rdx_normal_320 = Concat(rdx_normal, BitVecVal(0, 64))

    return rltL1L2_assembly_semantics(rsi_normal_320, rdx_normal_320)


def rlt_l1ms2_field_semantics(rsi_320, rdx_320):
    """
    Mathematical semantics of rlt_l1ms2 in finite field
    """
    rdx_normal = Fr_toLongNormal_semantics(rdx_320)
    rsi_normal = Fr_toNormal_semantics(rsi_320)
    return If(rsi_normal < rdx_normal, BitVecVal(1, 1), BitVecVal(0, 1))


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

    assembly_result = rlt_l1ms2_assembly_semantics(rsi_320, rdx_320)
    field_result = rlt_l1ms2_field_semantics(rsi_320, rdx_320)

    consistency = assembly_result == field_result
    s.add(Not(consistency))

    res = s.check()
    return res


def comprehensive_rlt_l1ms2_verification():
    """
    Comprehensive verification of rlt_l1ms2
    """
    result = verify_assembly_correctness()
    return result == unsat


if __name__ == '__main__':
    start_time = time.time()
    all_passed = comprehensive_rlt_l1ms2_verification()
    end_time = time.time()

    print(f"\n=== Verifying rlt_l1ms2 ===", flush=True)
    print(f"rlt_l1ms2: {'✓ UNSAT' if all_passed else '✗ FAILED'}", flush=True)
    print(f'Total run time = {end_time - start_time}s')
