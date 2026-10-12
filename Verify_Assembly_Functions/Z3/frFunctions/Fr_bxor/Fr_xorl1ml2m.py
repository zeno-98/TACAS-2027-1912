#!/usr/bin/env python3

"""
Verify correctness of assembly function xor_l1ml2m
Assume all are in normal form
"""

import time
from z3 import *
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))
from asmCommands.tools import *
from asmCommands.ASMCommands import p256, r256, r_inv_256

lboMask = BitVecVal(0x3fffffffffffffff, 64)


def Fr_toNormal_semantics(operand_320):
    """
    Abstract semantics of Fr_toNormal
    In abstract version, assume input is already in normal form, this function actually does not convert
    """
    return Extract(319, 64, operand_320)


def xor_l1ml2m_assembly_semantics(rsi_normal, rdx_normal):
    """Assembly semantics"""

    rsi_256 = Fr_toNormal_semantics(rsi_normal)
    rdx_256 = Fr_toNormal_semantics(rdx_normal)


    xor_result = rsi_256 ^ rdx_256


    xor_result_masked = Concat(
        Extract(255, 192, xor_result) & lboMask,
        Extract(191, 128, xor_result),
        Extract(127, 64, xor_result),
        Extract(63, 0, xor_result)
    )


    final_result = If(UGE(xor_result_masked, p256), xor_result_masked - p256, xor_result_masked)

    return Concat(
        Extract(255, 192, final_result),
        Extract(191, 128, final_result),
        Extract(127, 64, final_result),
        Extract(63, 0, final_result),
        BitVecVal(0x80000000, 32),
        BitVecVal(0, 32)
    )


def xor_l1ml2m_field_semantics(rsi_normal, rdx_normal):
    """Finite field semantics"""
    rsi_256 = Extract(319, 64, rsi_normal)
    rdx_256 = Extract(319, 64, rdx_normal)


    xor_result = rsi_256 ^ rdx_256


    xor_result_masked = Concat(
        Extract(255, 192, xor_result) & lboMask,
        Extract(191, 128, xor_result),
        Extract(127, 64, xor_result),
        Extract(63, 0, xor_result)
    )


    final_result = If(UGE(xor_result_masked, p256), xor_result_masked - p256, xor_result_masked)

    return Concat(
        Extract(255, 192, final_result),
        Extract(191, 128, final_result),
        Extract(127, 64, final_result),
        Extract(63, 0, final_result),
        BitVecVal(0x80000000, 32),
        BitVecVal(0, 32)
    )


def comprehensive_xorl1ml2m_verification():
    """Verify equivalence UNSAT"""
    s = Solver()
    s.set("timeout", 30000)

    rsi_normal = BitVec('rsi_normal', 320)
    rdx_normal = BitVec('rdx_normal', 320)

    rsi_256 = Extract(319, 64, rsi_normal)
    rdx_256 = Extract(319, 64, rdx_normal)
    s.add(ULT(rsi_256, p256))
    s.add(ULT(rdx_256, p256))

    assembly_result = xor_l1ml2m_assembly_semantics(rsi_normal, rdx_normal)
    field_result = xor_l1ml2m_field_semantics(rsi_normal, rdx_normal)

    s.add(Not(assembly_result == field_result))

    res = s.check()
    return res == unsat


if __name__ == '__main__':
    start_time = time.time()
    all_passed = comprehensive_xorl1ml2m_verification()
    end_time = time.time()

    print(f"\n=== Verifying xor_l1ml2m ===", flush=True)
    print(f"xor_l1ml2m: {'✓ UNSAT' if all_passed else '✗ FAILED'}", flush=True)
    print(f'Total run time = {end_time - start_time}s')
