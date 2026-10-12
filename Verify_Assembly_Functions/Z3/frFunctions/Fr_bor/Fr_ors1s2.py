#!/usr/bin/env python3

"""
Verify correctness of assembly function or_s1s2
Based on assembly code at lines 3970-4087 of fr.asm
Short format | Short format = Short format or Long format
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


def or_s1s2_assembly_semantics(rsi_320, rdx_320):
    """
    Bitwise operation semantics of assembly or_s1s2 - strictly model based on assembly code
    Based on assembly code at lines 3970-4087 of fr.asm
    Short format | Short format = Short format or Long format
    """

    eax = Extract(31, 0, rsi_320)
    ecx = Extract(31, 0, rdx_320)


    eax_negative = Extract(31, 31, eax) == 1
    ecx_negative = Extract(31, 31, ecx) == 1


    both_positive = And(Not(eax_negative), Not(ecx_negative))


    result_32_positive = eax | ecx


    positive_result = Concat(
        BitVecVal(0, 256),
        result_32_positive,
        BitVecVal(0, 32)
    )


    rsi_long = Fr_toLongNormal_semantics(rsi_320)
    rdx_long = Fr_toLongNormal_semantics(rdx_320)


    rsi_low = Extract(63, 0, rsi_long)
    rsi_16 = Extract(127, 64, rsi_long)
    rsi_24 = Extract(191, 128, rsi_long)
    rsi_32 = Extract(255, 192, rsi_long)

    rdx_low = Extract(63, 0, rdx_long)
    rdx_16 = Extract(127, 64, rdx_long)
    rdx_24 = Extract(191, 128, rdx_long)
    rdx_32 = Extract(255, 192, rdx_long)

    result_low = rsi_low | rdx_low
    result_16 = rsi_16 | rdx_16
    result_24 = rsi_24 | rdx_24
    result_32 = rsi_32 | rdx_32
    result_32_masked = result_32 & lboMask


    or_result = Concat(result_32_masked, result_24, result_16, result_low)


    needs_sub_q = UGE(or_result, p256)


    final_result = If(needs_sub_q, or_result - p256, or_result)


    negative_result = Concat(
        Extract(255, 192, final_result),
        Extract(191, 128, final_result),
        Extract(127, 64, final_result),
        Extract(63, 0, final_result),
        BitVecVal(0x80000000, 32),
        BitVecVal(0, 32)
    )


    return If(both_positive, positive_result, negative_result)


def verify_assembly_correctness():
    """
    Verify correctness of assembly function
    """
    s = Solver()

    rsi_320 = BitVec('rsi_320', 320)
    rdx_320 = BitVec('rdx_320', 320)


    rsi_format_flags = Extract(63, 32, rsi_320)
    rdx_format_flags = Extract(63, 32, rdx_320)
    s.add(rsi_format_flags == 0x00000000)
    s.add(rdx_format_flags == 0x00000000)


    assembly_result = or_s1s2_assembly_semantics(rsi_320, rdx_320)


    result_math = Extract(319, 64, assembly_result)
    result_format = Extract(63, 32, assembly_result)


    result_in_field = Or(
        result_format != 0x80000000,
        ULT(result_math, p256)
    )


    basic_properties = result_in_field
    s.add(Not(basic_properties))

    res = s.check()
    return res


def verify_bitwise_or_correctness():
    """
    Verify that assembly function result is indeed the result of bitwise OR of two operands after format unification
    """
    s = Solver()

    rsi_320 = BitVec('rsi_320', 320)
    rdx_320 = BitVec('rdx_320', 320)


    rsi_format_flags = Extract(63, 32, rsi_320)
    rdx_format_flags = Extract(63, 32, rdx_320)
    s.add(rsi_format_flags == 0x00000000)
    s.add(rdx_format_flags == 0x00000000)


    assembly_result = or_s1s2_assembly_semantics(rsi_320, rdx_320)


    eax = Extract(31, 0, rsi_320)
    ecx = Extract(31, 0, rdx_320)

    eax_negative = Extract(31, 31, eax) == 1
    ecx_negative = Extract(31, 31, ecx) == 1


    has_negative = Or(eax_negative, ecx_negative)


    rsi_long = Fr_toLongNormal_semantics(rsi_320)
    rdx_long = Fr_toLongNormal_semantics(rdx_320)


    expected_or_result_negative = rsi_long | rdx_long


    expected_or_result_masked_negative = Concat(
        Extract(255, 192, expected_or_result_negative) & lboMask,
        Extract(191, 128, expected_or_result_negative),
        Extract(127, 64, expected_or_result_negative),
        Extract(63, 0, expected_or_result_negative)
    )


    needs_subtraction_negative = UGE(expected_or_result_masked_negative, p256)
    expected_final_result_negative = If(needs_subtraction_negative, expected_or_result_masked_negative - p256, expected_or_result_masked_negative)


    expected_result_negative = Concat(
        Extract(255, 192, expected_final_result_negative),
        Extract(191, 128, expected_final_result_negative),
        Extract(127, 64, expected_final_result_negative),
        Extract(63, 0, expected_final_result_negative),
        BitVecVal(0x80000000, 32),
        BitVecVal(0, 32)
    )


    expected_or_result_positive = eax | ecx


    expected_result_positive = Concat(
        BitVecVal(0, 256),
        expected_or_result_positive,
        BitVecVal(0, 32)
    )


    expected_result = If(has_negative, expected_result_negative, expected_result_positive)


    correctness = assembly_result == expected_result
    s.add(Not(correctness))

    res = s.check()
    return res


def comprehensive_verification_Fr_ors1s2():
    """
    Comprehensive verification of or_s1s2 assembly operation correctness
    """
    result1 = verify_assembly_correctness()
    result2 = verify_bitwise_or_correctness()
    return result1 == unsat and result2 == unsat


if __name__ == '__main__':
    start_time = time.time()
    all_passed = comprehensive_verification_Fr_ors1s2()
    end_time = time.time()

    print(f"\n=== Verifying or_s1s2 ===", flush=True)
    print(f"or_s1s2: {'✓ UNSAT' if all_passed else '✗ FAILED'}", flush=True)
    print(f'Total run time = {end_time - start_time}s')
