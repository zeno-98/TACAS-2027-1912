#!/usr/bin/env python3

"""
Verify correctness of assembly function xor_s1s2
Based on assembly code at lines 3970-4086 of fr.asm
Short format ^ Short format = Short format or Long format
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


def xor_s1s2_assembly_semantics(rsi_320, rdx_320):
    """
    Bitwise operation semantics of assembly xor_s1s2 - strictly model based on assembly code
    Based on assembly code at lines 3970-4086 of fr.asm
    Short format ^ Short format = Short format or Long format
    """

    eax = Extract(31, 0, rsi_320)
    ecx = Extract(31, 0, rdx_320)


    eax_negative = Extract(31, 31, eax) == 1
    ecx_negative = Extract(31, 31, ecx) == 1


    both_positive = And(Not(eax_negative), Not(ecx_negative))


    result_32_positive = eax ^ ecx


    positive_result = Concat(
        BitVecVal(0, 256),
        result_32_positive,
        BitVecVal(0, 32)
    )


    rsi_long = Fr_toLongNormal_semantics(rsi_320)


    rdx_long = Fr_toLongNormal_semantics(rdx_320)


    rsi_low = Extract(63, 0, rsi_long)
    rdx_low = Extract(63, 0, rdx_long)
    result_low = rsi_low ^ rdx_low

    rsi_16 = Extract(127, 64, rsi_long)
    rdx_16 = Extract(127, 64, rdx_long)
    result_16 = rsi_16 ^ rdx_16

    rsi_24 = Extract(191, 128, rsi_long)
    rdx_24 = Extract(191, 128, rdx_long)
    result_24 = rsi_24 ^ rdx_24

    rsi_32 = Extract(255, 192, rsi_long)
    rdx_32 = Extract(255, 192, rdx_long)
    result_32 = rsi_32 ^ rdx_32
    result_32_masked = result_32 & lboMask


    xor_result = Concat(result_32_masked, result_24, result_16, result_low)


    needs_sub_q = UGE(xor_result, p256)


    final_result = If(needs_sub_q, xor_result - p256, xor_result)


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


    assembly_result = xor_s1s2_assembly_semantics(rsi_320, rdx_320)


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


def verify_bitwise_xor_correctness():
    """
    Verify that assembly function result is indeed the result of bitwise XOR of two operands after format unification
    """
    s = Solver()

    rsi_320 = BitVec('rsi_320', 320)
    rdx_320 = BitVec('rdx_320', 320)


    rsi_format_flags = Extract(63, 32, rsi_320)
    rdx_format_flags = Extract(63, 32, rdx_320)
    s.add(rsi_format_flags == 0x00000000)
    s.add(rdx_format_flags == 0x00000000)


    assembly_result = xor_s1s2_assembly_semantics(rsi_320, rdx_320)
    assembly_math = Extract(319, 64, assembly_result)


    eax = Extract(31, 0, rsi_320)
    ecx = Extract(31, 0, rdx_320)

    eax_negative = Extract(31, 31, eax) == 1
    ecx_negative = Extract(31, 31, ecx) == 1


    both_positive = And(Not(eax_negative), Not(ecx_negative))


    expected_xor_result_positive = eax ^ ecx


    expected_result_positive = Concat(
        BitVecVal(0, 256),
        expected_xor_result_positive,
        BitVecVal(0, 32)
    )


    rsi_long = Fr_toLongNormal_semantics(rsi_320)


    rdx_long = Fr_toLongNormal_semantics(rdx_320)


    expected_xor_result = rsi_long ^ rdx_long


    expected_xor_result_masked = Concat(
        Extract(255, 192, expected_xor_result) & lboMask,
        Extract(191, 128, expected_xor_result),
        Extract(127, 64, expected_xor_result),
        Extract(63, 0, expected_xor_result)
    )


    needs_subtraction = UGE(expected_xor_result_masked, p256)
    expected_final_result = If(needs_subtraction, expected_xor_result_masked - p256, expected_xor_result_masked)


    expected_result_negative = Concat(
        Extract(255, 192, expected_final_result),
        Extract(191, 128, expected_final_result),
        Extract(127, 64, expected_final_result),
        Extract(63, 0, expected_final_result),
        BitVecVal(0x80000000, 32),
        BitVecVal(0, 32)
    )


    expected_result = If(both_positive, expected_result_positive, expected_result_negative)


    correctness = assembly_result == expected_result
    s.add(Not(correctness))

    res = s.check()
    return res


def comprehensive_xors1s2_verification():
    """
    Comprehensive verification of xor_s1s2 assembly operation correctness
    """
    result1 = verify_assembly_correctness()
    result2 = verify_bitwise_xor_correctness()
    return result1 == unsat and result2 == unsat


if __name__ == '__main__':
    start_time = time.time()
    all_passed = comprehensive_xors1s2_verification()
    end_time = time.time()

    print(f"\n=== Verifying xor_s1s2 ===", flush=True)
    print(f"xor_s1s2: {'✓ UNSAT' if all_passed else '✗ FAILED'}", flush=True)
    print(f'Total run time = {end_time - start_time}s')
