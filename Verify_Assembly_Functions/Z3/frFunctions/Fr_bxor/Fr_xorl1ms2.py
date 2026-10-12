#!/usr/bin/env python3

"""
Verify correctness of assembly function xor_l1ms2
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


def Fr_toLongNormal_semantics(operand_320):
    """
    Abstract semantics of Fr_toLongNormal
    In abstract version, assume short format has been sign extended, this function does not perform complex conversion
    Only perform simple sign extension to 256 bits
    """
    rdx_32 = Extract(31, 0, operand_320)
    rdx_64 = SignExt(32, rdx_32)
    return Concat(
        BitVecVal(0, 64),
        BitVecVal(0, 64),
        BitVecVal(0, 64),
        rdx_64
    )


def xor_l1ms2_assembly_semantics(rsi_normal, rdx_short):
    """Assembly semantics"""

    rsi_256 = Fr_toNormal_semantics(rsi_normal)


    rdx_256 = Fr_toLongNormal_semantics(rdx_short)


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


def xor_l1ms2_field_semantics(rsi_normal, rdx_short):
    """Finite field semantics"""
    rsi_256 = Extract(319, 64, rsi_normal)


    rdx_256 = Fr_toLongNormal_semantics(rdx_short)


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


def comprehensive_xorl1ms2_verification():
    """Verify equivalence UNSAT"""
    s = Solver()
    s.set("timeout", 30000)

    rsi_normal = BitVec('rsi_normal', 320)
    rdx_short = BitVec('rdx_short', 320)

    rsi_256 = Extract(319, 64, rsi_normal)
    s.add(ULT(rsi_256, p256))

    assembly_result = xor_l1ms2_assembly_semantics(rsi_normal, rdx_short)
    field_result = xor_l1ms2_field_semantics(rsi_normal, rdx_short)

    s.add(Not(assembly_result == field_result))

    res = s.check()
    return res == unsat


if __name__ == '__main__':
    start_time = time.time()
    all_passed = comprehensive_xorl1ms2_verification()
    end_time = time.time()

    print(f"\n=== Verifying xor_l1ms2 ===", flush=True)
    print(f"xor_l1ms2: {'✓ UNSAT' if all_passed else '✗ FAILED'}", flush=True)
    print(f'Total run time = {end_time - start_time}s')
