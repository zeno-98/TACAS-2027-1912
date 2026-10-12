#!/usr/bin/env python3

"""
Verify correctness of assembly function and_l1nl2m
Based on assembly code at lines 3663-3750 of fr.asm
Long normal format & Long Montgomery format = Long format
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
    Equivalent semantics of Fr_toNormal: convert Montgomery number to normal number
    operand * r_inv % p
    """

    operand_256 = Extract(319, 64, operand_320)


    result = (operand_256 * r_inv_256) % p256

    return result


def and_l1nl2m_assembly_semantics(rsi_320, rdx_320):
    """
    Bitwise operation semantics of assembly and_l1nl2m - strictly model based on assembly code
    Based on assembly code at lines 3663-3750 of fr.asm
    Long normal format & Long Montgomery format = Long format
    """

    rdx_normal = Fr_toNormal_semantics(rdx_320)


    rsi_low = Extract(63, 0, Extract(319, 64, rsi_320))
    rsi_16 = Extract(127, 64, Extract(319, 64, rsi_320))
    rsi_24 = Extract(191, 128, Extract(319, 64, rsi_320))
    rsi_32 = Extract(255, 192, Extract(319, 64, rsi_320))


    rdx_low = Extract(63, 0, rdx_normal)
    rdx_16 = Extract(127, 64, rdx_normal)
    rdx_24 = Extract(191, 128, rdx_normal)
    rdx_32 = Extract(255, 192, rdx_normal)


    result_low = rsi_low & rdx_low
    result_16 = rsi_16 & rdx_16
    result_24 = rsi_24 & rdx_24
    result_32 = rsi_32 & rdx_32
    result_32_masked = result_32 & lboMask


    and_result = Concat(result_32_masked, result_24, result_16, result_low)


    needs_sub_q = UGE(and_result, p256)


    final_result = If(needs_sub_q, and_result - p256, and_result)


    return Concat(
        Extract(255, 192, final_result),
        Extract(191, 128, final_result),
        Extract(127, 64, final_result),
        Extract(63, 0, final_result),
        BitVecVal(0x80000000, 32),
        BitVecVal(0, 32)
    )


def verify_assembly_correctness():
    """
    Verify correctness of assembly function
    """
    s = Solver()
    s.set("timeout", 30000)

    rsi_320 = BitVec('rsi_320', 320)
    rdx_320 = BitVec('rdx_320', 320)


    rsi_format_flags = Extract(63, 32, rsi_320)
    rdx_format_flags = Extract(63, 32, rdx_320)
    s.add(rsi_format_flags == 0x80000000)
    s.add(rdx_format_flags == 0xC0000000)


    rsi_256 = Extract(319, 64, rsi_320)
    rdx_256 = Extract(319, 64, rdx_320)
    s.add(ULT(rsi_256, p256))
    s.add(ULT(rdx_256, p256))


    assembly_result = and_l1nl2m_assembly_semantics(rsi_320, rdx_320)


    assembly_math = Extract(319, 64, assembly_result)


    result_in_field = ULT(assembly_math, p256)


    result_format = Extract(63, 32, assembly_result)
    correct_format = result_format == 0x80000000


    basic_properties = And(result_in_field, correct_format)
    s.add(Not(basic_properties))

    res = s.check()
    return res


def verify_bitwise_and_correctness():
    """
    Verify that assembly function result is indeed the result of bitwise AND of two operands after format unification
    """
    s = Solver()
    s.set("timeout", 30000)

    rsi_320 = BitVec('rsi_320', 320)
    rdx_320 = BitVec('rdx_320', 320)


    rsi_format_flags = Extract(63, 32, rsi_320)
    rdx_format_flags = Extract(63, 32, rdx_320)
    s.add(rsi_format_flags == 0x80000000)
    s.add(rdx_format_flags == 0xC0000000)


    rsi_256 = Extract(319, 64, rsi_320)
    rdx_256 = Extract(319, 64, rdx_320)
    s.add(ULT(rsi_256, p256))
    s.add(ULT(rdx_256, p256))


    assembly_result = and_l1nl2m_assembly_semantics(rsi_320, rdx_320)
    assembly_math = Extract(319, 64, assembly_result)


    rdx_normal = Fr_toNormal_semantics(rdx_320)


    expected_and_result = rsi_256 & rdx_normal


    expected_and_result_masked = Concat(
        Extract(255, 192, expected_and_result) & lboMask,
        Extract(191, 128, expected_and_result),
        Extract(127, 64, expected_and_result),
        Extract(63, 0, expected_and_result)
    )


    needs_subtraction = UGE(expected_and_result_masked, p256)
    expected_final_result = If(needs_subtraction, expected_and_result_masked - p256, expected_and_result_masked)


    correctness = assembly_math == expected_final_result
    s.add(Not(correctness))

    res = s.check()
    return res


def comprehensive_verification_Fr_andl1nl2m():
    """
    Comprehensive verification of and_l1nl2m assembly operation correctness
    """
    result1 = verify_assembly_correctness()
    result2 = verify_bitwise_and_correctness()
    return result1 == unsat and result2 == unsat


if __name__ == '__main__':
    start_time = time.time()
    all_passed = comprehensive_verification_Fr_andl1nl2m()
    end_time = time.time()

    print(f"\n=== Verifying and_l1nl2m ===", flush=True)
    print(f"and_l1nl2m: {'✓ UNSAT' if all_passed else '✗ FAILED'}", flush=True)
    print(f'Total run time = {end_time - start_time}s')
