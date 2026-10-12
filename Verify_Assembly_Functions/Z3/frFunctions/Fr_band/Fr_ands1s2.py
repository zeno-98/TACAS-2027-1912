#!/usr/bin/env python3

"""
Verify equivalence between assembly function and_s1s2 and finite field bitwise AND operation
Final version: correctly handle negative number conversion and finite field operations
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


def and_s1s2_assembly_semantics(rsi_320, rdx_320):
    """
    Bitwise operation semantics of assembly and_s1s2 - strictly model based on assembly code
    Based on assembly code at lines 2741-2857 of fr.asm
    """

    eax = Extract(31, 0, rsi_320)
    ecx = Extract(31, 0, rdx_320)


    eax_negative = Extract(31, 31, eax) == 1
    ecx_negative = Extract(31, 31, ecx) == 1
    both_positive = And(eax_negative == False, ecx_negative == False)


    rdx_fast = eax & ecx
    positive_result = Concat(
        BitVecVal(0, 224),
        rdx_fast,
        BitVecVal(0x00000000, 32),
        BitVecVal(0, 32)
    )


    rsi_long = Fr_toLongNormal_semantics(rsi_320)

    rdx_long = Fr_toLongNormal_semantics(rdx_320)


    rax_8_16 = Extract(63, 0, rsi_long) & Extract(63, 0, rdx_long)
    rax_16_24 = Extract(127, 64, rsi_long) & Extract(127, 64, rdx_long)
    rax_24_32 = Extract(191, 128, rsi_long) & Extract(191, 128, rdx_long)


    rax_32_40 = Extract(255, 192, rsi_long) & Extract(255, 192, rdx_long)
    rax_32_40_masked = rax_32_40 & lboMask


    and_result = Concat(rax_32_40_masked, rax_24_32, rax_16_24, rax_8_16)


    needs_sub_q = UGE(and_result, p256)


    final_result = If(needs_sub_q, and_result - p256, and_result)


    negative_result = Concat(
        Extract(255, 192, final_result),
        Extract(191, 128, final_result),
        Extract(127, 64, final_result),
        Extract(63, 0, final_result),
        BitVecVal(0x80000000, 32),
        BitVecVal(0, 32)
    )


    return If(both_positive, positive_result, negative_result)


def field_and_semantics_corrected(operand1_32, operand2_32):
    """
    Mathematical semantics of bitwise AND operation in finite field - correctly handle 32-bit to 256-bit conversion
    Input: two 32-bit integers
    Output: finite field bitwise AND result (256 bits)
    """


    operand1_sign = Extract(31, 31, operand1_32) == 1
    operand2_sign = Extract(31, 31, operand2_32) == 1


    operand1_positive = ZeroExt(224, operand1_32)
    operand2_positive = ZeroExt(224, operand2_32)


    operand1_negative = SignExt(224, operand1_32) + p256
    operand2_negative = SignExt(224, operand2_32) + p256


    field_operand1 = If(operand1_sign, operand1_negative, operand1_positive)
    field_operand2 = If(operand2_sign, operand2_negative, operand2_positive)


    field_operand1 = field_operand1 % p256
    field_operand2 = field_operand2 % p256


    bitwise_and_result = field_operand1 & field_operand2


    masked_result = Concat(
        Extract(255, 192, bitwise_and_result) & lboMask,
        Extract(191, 128, bitwise_and_result),
        Extract(127, 64, bitwise_and_result),
        Extract(63, 0, bitwise_and_result)
    )


    needs_subtraction = UGE(masked_result, p256)
    field_result = If(needs_subtraction, masked_result - p256, masked_result)

    return field_result


def verify_equivalence_corrected():
    """
    Verify equivalence between assembly function and_s1s2 and finite field bitwise AND operation - corrected version
    """
    s = Solver()
    s.set("timeout", 30000)

    rsi_320 = BitVec('rsi_320', 320)
    rdx_320 = BitVec('rdx_320', 320)


    rsi_format_flags = Extract(63, 32, rsi_320)
    rdx_format_flags = Extract(63, 32, rdx_320)
    s.add(rsi_format_flags == 0x00000000)
    s.add(rdx_format_flags == 0x00000000)


    eax = Extract(31, 0, rsi_320)
    ecx = Extract(31, 0, rdx_320)


    assembly_result = and_s1s2_assembly_semantics(rsi_320, rdx_320)


    field_math_result = field_and_semantics_corrected(eax, ecx)


    assembly_format = Extract(63, 32, assembly_result)
    is_short_format = assembly_format == 0x00000000


    assembly_short_val = Extract(95, 64, assembly_result)
    assembly_short_sign = Extract(31, 31, assembly_short_val) == 1
    assembly_short_positive = ZeroExt(224, assembly_short_val)
    assembly_short_negative = SignExt(224, assembly_short_val) + p256
    assembly_short_field = If(assembly_short_sign, assembly_short_negative, assembly_short_positive) % p256


    assembly_long_val = Extract(319, 64, assembly_result)

    assembly_math_result = If(is_short_format, assembly_short_field, assembly_long_val)


    consistency = assembly_math_result == field_math_result
    s.add(Not(consistency))

    res = s.check()
    return res


def comprehensive_verification_Fr_ands1s2():
    """
    Comprehensive verification of and_s1s2 equivalence
    """
    result = verify_equivalence_corrected()
    return result == unsat


if __name__ == '__main__':
    start_time = time.time()
    all_passed = comprehensive_verification_Fr_ands1s2()
    end_time = time.time()

    print(f"\n=== Verifying and_s1s2 ===", flush=True)
    print(f"and_s1s2: {'✓ UNSAT' if all_passed else '✗ FAILED'}", flush=True)
    print(f'Total run time = {end_time - start_time}s')
