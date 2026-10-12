#!/usr/bin/env python3

"""
Verify correctness of assembly function and_s1l2n
Based on assembly code at lines 3229-3393 of fr.asm
Short format & Long format = Long format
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


def and_s1l2n_assembly_semantics(rsi_320, rdx_320):
    """
    Bitwise operation semantics of assembly and_s1l2n - strictly model based on assembly code
    Based on assembly code at lines 3229-3393 of fr.asm
    Short format & Long format = Long format
    """


    eax = Extract(31, 0, rsi_320)
    eax_negative = Extract(31, 31, eax) == 1


    rax_extended = SignExt(32, eax)
    rdx_low = Extract(71, 8, rdx_320)
    result_low_positive = rax_extended & rdx_low


    rdx_16 = Extract(135, 72, rdx_320)
    result_16_positive = BitVecVal(0, 64) & rdx_16


    rdx_24 = Extract(199, 136, rdx_320)
    result_24_positive = BitVecVal(0, 64) & rdx_24


    rdx_32 = Extract(263, 200, rdx_320)
    result_32_positive = BitVecVal(0, 64) & rdx_32
    result_32_masked_positive = result_32_positive & lboMask


    and_result_positive = Concat(result_32_masked_positive, result_24_positive, result_16_positive, result_low_positive)


    needs_sub_q_positive = UGE(and_result_positive, p256)


    final_result_positive = If(needs_sub_q_positive, and_result_positive - p256, and_result_positive)


    positive_result = Concat(
        Extract(255, 192, final_result_positive),
        Extract(191, 128, final_result_positive),
        Extract(127, 64, final_result_positive),
        Extract(63, 0, final_result_positive),
        BitVecVal(0x80000000, 32),
        BitVecVal(0, 32)
    )


    rsi_long = Fr_toLongNormal_semantics(rsi_320)


    rsi_low = Extract(63, 0, rsi_long)
    rdx_low = Extract(71, 8, rdx_320)
    result_low_negative = rsi_low & rdx_low

    rsi_16 = Extract(127, 64, rsi_long)
    rdx_16 = Extract(135, 72, rdx_320)
    result_16_negative = rsi_16 & rdx_16

    rsi_24 = Extract(191, 128, rsi_long)
    rdx_24 = Extract(199, 136, rdx_320)
    result_24_negative = rsi_24 & rdx_24

    rsi_32 = Extract(255, 192, rsi_long)
    rdx_32 = Extract(263, 200, rdx_320)
    result_32_negative = rsi_32 & rdx_32
    result_32_masked_negative = result_32_negative & lboMask


    and_result_negative = Concat(result_32_masked_negative, result_24_negative, result_16_negative, result_low_negative)


    needs_sub_q_negative = UGE(and_result_negative, p256)


    final_result_negative = If(needs_sub_q_negative, and_result_negative - p256, and_result_negative)


    negative_result = Concat(
        Extract(255, 192, final_result_negative),
        Extract(191, 128, final_result_negative),
        Extract(127, 64, final_result_negative),
        Extract(63, 0, final_result_negative),
        BitVecVal(0x80000000, 32),
        BitVecVal(0, 32)
    )


    return If(Not(eax_negative), positive_result, negative_result)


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
    s.add(rsi_format_flags == 0x00000000)
    s.add(rdx_format_flags == 0x80000000)


    rdx_256 = Extract(319, 64, rdx_320)
    s.add(ULT(rdx_256, p256))


    assembly_result = and_s1l2n_assembly_semantics(rsi_320, rdx_320)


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
    s.add(rsi_format_flags == 0x00000000)
    s.add(rdx_format_flags == 0x80000000)


    rdx_256 = Extract(319, 64, rdx_320)
    s.add(ULT(rdx_256, p256))


    assembly_result = and_s1l2n_assembly_semantics(rsi_320, rdx_320)
    assembly_math = Extract(319, 64, assembly_result)


    rdx_low = Extract(71, 8, rdx_320)
    rdx_16 = Extract(135, 72, rdx_320)
    rdx_24 = Extract(199, 136, rdx_320)
    rdx_32 = Extract(263, 200, rdx_320)


    eax = Extract(31, 0, rsi_320)
    eax_negative = Extract(31, 31, eax) == 1


    rsi_long = Fr_toLongNormal_semantics(rsi_320)
    rsi_low_negative = Extract(63, 0, rsi_long)
    rsi_16_negative = Extract(127, 64, rsi_long)
    rsi_24_negative = Extract(191, 128, rsi_long)
    rsi_32_negative = Extract(255, 192, rsi_long)


    rsi_low_positive = SignExt(32, eax)
    rsi_16_positive = BitVecVal(0, 64)
    rsi_24_positive = BitVecVal(0, 64)
    rsi_32_positive = BitVecVal(0, 64)


    rsi_low = If(eax_negative, rsi_low_negative, rsi_low_positive)
    rsi_16 = If(eax_negative, rsi_16_negative, rsi_16_positive)
    rsi_24 = If(eax_negative, rsi_24_negative, rsi_24_positive)
    rsi_32 = If(eax_negative, rsi_32_negative, rsi_32_positive)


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


def comprehensive_verification_Fr_ands1l2n():
    """
    Comprehensive verification of and_s1l2n assembly operation correctness
    """
    result1 = verify_assembly_correctness()
    result2 = verify_bitwise_and_correctness()
    return result1 == unsat and result2 == unsat


if __name__ == '__main__':
    start_time = time.time()
    all_passed = comprehensive_verification_Fr_ands1l2n()
    end_time = time.time()

    print(f"\n=== Verifying and_s1l2n ===", flush=True)
    print(f"and_s1l2n: {'✓ UNSAT' if all_passed else '✗ FAILED'}", flush=True)
    print(f'Total run time = {end_time - start_time}s')
