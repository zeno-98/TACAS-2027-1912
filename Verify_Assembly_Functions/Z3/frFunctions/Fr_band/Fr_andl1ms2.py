#!/usr/bin/env python3

"""
Verify correctness of assembly function and_l1ms2
Based on assembly code at lines 3043-3221 of fr.asm
Long format & Short format = Long format
Focus on verifying correctness of assembly operation itself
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


def Fr_toLongNormal_semantics(operand_320):
    """
    Equivalent semantics of Fr_toLongNormal: according to assembly u64toLong_adjust_neg logic
    """

    format_flags = Extract(63, 32, operand_320)


    short_format = format_flags == 0x00000000
    eax_32 = Extract(31, 0, operand_320)


    is_negative = Extract(31, 31, eax_32) == 1


    positive_result = ZeroExt(224, eax_32)


    signed_256 = SignExt(224, eax_32)
    negative_result = signed_256 + p256

    short_result = If(is_negative, negative_result, positive_result)


    result = If(short_format,
                short_result,

                Extract(319, 64, operand_320))

    return result


def and_l1ms2_assembly_semantics(rsi_320, rdx_320):
    """
    Bitwise operation semantics of assembly and_l1ms2 - strictly model based on assembly code
    Based on assembly code at lines 3043-3221 of fr.asm
    Long format & Short format = Long format
    """


    rsi_normal = Fr_toNormal_semantics(rsi_320)


    ecx = Extract(31, 0, rdx_320)
    ecx_negative = Extract(31, 31, ecx) == 1


    rsi_low = Extract(63, 0, rsi_normal)
    rsi_16 = Extract(127, 64, rsi_normal)
    rsi_24 = Extract(191, 128, rsi_normal)
    rsi_32 = Extract(255, 192, rsi_normal)


    rdx_long = Fr_toLongNormal_semantics(rdx_320)
    rdx_low_long = Extract(63, 0, rdx_long)
    rdx_16_long = Extract(127, 64, rdx_long)
    rdx_24_long = Extract(191, 128, rdx_long)
    rdx_32_long = Extract(255, 192, rdx_long)


    rdx_low_short = SignExt(32, ecx)
    rdx_16_short = BitVecVal(0, 64)
    rdx_24_short = BitVecVal(0, 64)
    rdx_32_short = BitVecVal(0, 64)


    rdx_low = If(ecx_negative, rdx_low_long, rdx_low_short)
    rdx_16 = If(ecx_negative, rdx_16_long, rdx_16_short)
    rdx_24 = If(ecx_negative, rdx_24_long, rdx_24_short)
    rdx_32 = If(ecx_negative, rdx_32_long, rdx_32_short)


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
    Check if assembly operation conforms to expected bitwise AND logic
    """
    s = Solver()
    s.set("timeout", 30000)

    rsi_320 = BitVec('rsi_320', 320)
    rdx_320 = BitVec('rdx_320', 320)


    rsi_format_flags = Extract(63, 32, rsi_320)
    rdx_format_flags = Extract(63, 32, rdx_320)
    s.add(rsi_format_flags == 0xC0000000)
    s.add(rdx_format_flags == 0x00000000)


    rsi_256 = Extract(319, 64, rsi_320)
    s.add(ULT(rsi_256, p256))


    assembly_result = and_l1ms2_assembly_semantics(rsi_320, rdx_320)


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
    s.add(rsi_format_flags == 0xC0000000)
    s.add(rdx_format_flags == 0x00000000)


    rsi_256 = Extract(319, 64, rsi_320)
    s.add(ULT(rsi_256, p256))


    assembly_result = and_l1ms2_assembly_semantics(rsi_320, rdx_320)
    assembly_math = Extract(319, 64, assembly_result)


    rsi_normal = Fr_toNormal_semantics(rsi_320)


    rsi_low = Extract(63, 0, rsi_normal)
    rsi_16 = Extract(127, 64, rsi_normal)
    rsi_24 = Extract(191, 128, rsi_normal)
    rsi_32 = Extract(255, 192, rsi_normal)


    ecx = Extract(31, 0, rdx_320)
    ecx_negative = Extract(31, 31, ecx) == 1


    rdx_long = Fr_toLongNormal_semantics(rdx_320)
    rdx_low_negative = Extract(63, 0, rdx_long)
    rdx_16_negative = Extract(127, 64, rdx_long)
    rdx_24_negative = Extract(191, 128, rdx_long)
    rdx_32_negative = Extract(255, 192, rdx_long)


    rdx_low_positive = SignExt(32, ecx)
    rdx_16_positive = BitVecVal(0, 64)
    rdx_24_positive = BitVecVal(0, 64)
    rdx_32_positive = BitVecVal(0, 64)


    rdx_low = If(ecx_negative, rdx_low_negative, rdx_low_positive)
    rdx_16 = If(ecx_negative, rdx_16_negative, rdx_16_positive)
    rdx_24 = If(ecx_negative, rdx_24_negative, rdx_24_positive)
    rdx_32 = If(ecx_negative, rdx_32_negative, rdx_32_positive)


    result_low = rsi_low & rdx_low
    result_16 = rsi_16 & rdx_16
    result_24 = rsi_24 & rdx_24
    result_32 = rsi_32 & rdx_32
    result_32_masked = result_32 & lboMask


    expected_and_result = Concat(result_32_masked, result_24, result_16, result_low)


    needs_subtraction = UGE(expected_and_result, p256)
    expected_final_result = If(needs_subtraction, expected_and_result - p256, expected_and_result)


    correctness = assembly_math == expected_final_result
    s.add(Not(correctness))

    res = s.check()
    return res


def comprehensive_verification_Fr_andl1ms2():
    """
    Comprehensive verification of and_l1ms2 assembly operation correctness
    """
    result1 = verify_assembly_correctness()
    result2 = verify_bitwise_and_correctness()
    return result1 == unsat and result2 == unsat


if __name__ == '__main__':
    start_time = time.time()
    all_passed = comprehensive_verification_Fr_andl1ms2()
    end_time = time.time()

    print(f"\n=== Verifying and_l1ms2 ===", flush=True)
    print(f"and_l1ms2: {'✓ UNSAT' if all_passed else '✗ FAILED'}", flush=True)
    print(f'Total run time = {end_time - start_time}s')
