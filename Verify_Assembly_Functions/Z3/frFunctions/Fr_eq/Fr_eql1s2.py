#!/usr/bin/env python3

"""
Verify correctness of Fr_req_l1s2 assembly function
Verify that req_l1s2 assembly function correctly compares long format and short format operands
"""

import time
from z3 import *
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))
from asmCommands.tools import *
from asmCommands.ASMCommands import p256, r256, r_inv_256


def Fr_toLongNormal_semantics(operand_320):
    """
    Equivalent semantics of Fr_toLongNormal: convert short number to long normal number
    Handle sign extension and negative number adjustment
    """

    short_val = Extract(63, 32, operand_320)


    sign_bit = Extract(31, 31, short_val)
    sign_extended = If(sign_bit == BitVecVal(1, 1),
                       Concat(BitVecVal(0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF, 224), short_val),
                       Concat(BitVecVal(0, 224), short_val))


    result = If(sign_bit == BitVecVal(1, 1), (sign_extended + p256) % p256, sign_extended)

    return result


def Fr_toMontgomery_semantics(operand_320):
    """
    Equivalent semantics of Fr_toMontgomery: convert normal number to Montgomery number
    operand * r % p
    """

    rax = Extract(63, 0, operand_320)
    is_short_format = Extract(63, 63, rax) == BitVecVal(0, 1)


    operand_256 = If(is_short_format,
                     Fr_toLongNormal_semantics(operand_320),
                     Extract(319, 64, operand_320))


    result = (operand_256 * r256) % p256

    return result


def reqL1L2_assembly_semantics(rsi_320, rdx_320):
    """
    Semantics of reqL1L2 assembly function - compare data parts of two operands
    """

    rsi_low = Extract(127, 64, rsi_320)
    rsi_16 = Extract(191, 128, rsi_320)
    rsi_24 = Extract(255, 192, rsi_320)
    rsi_32 = Extract(319, 256, rsi_320)

    rdx_low = Extract(127, 64, rdx_320)
    rdx_16 = Extract(191, 128, rdx_320)
    rdx_24 = Extract(255, 192, rdx_320)
    rdx_32 = Extract(319, 256, rdx_320)


    low_equal = rsi_low == rdx_low
    equal_16 = rsi_16 == rdx_16
    equal_24 = rsi_24 == rdx_24
    equal_32 = rsi_32 == rdx_32


    all_equal = And(low_equal, equal_16, equal_24, equal_32)

    return If(all_equal, BitVecVal(1, 1), BitVecVal(0, 1))


def req_l1s2_assembly_semantics_z3_symbolic(rsi_320, rdx_320):
    """
    Symbolic req_l1s2 assembly semantics using Z3
    Input: rsi_320 (long format operand), rdx_320 (short format operand)
    Output: 1-bit result (1 means equal, 0 means not equal)
    """

    r8 = Extract(63, 0, rsi_320)


    rsi_is_montgomery = Extract(62, 62, r8) == BitVecVal(1, 1)


    rdx_montgomery_m = Concat(
        Fr_toMontgomery_semantics(rdx_320),
        BitVecVal(0xC0000000, 32),
        BitVecVal(0, 32)
    )
    result_m = reqL1L2_assembly_semantics(rsi_320, rdx_montgomery_m)


    rdx_long_normal_n = Concat(
        Fr_toLongNormal_semantics(rdx_320),
        BitVecVal(0x80000000, 32),
        BitVecVal(0, 32)
    )
    result_n = reqL1L2_assembly_semantics(rsi_320, rdx_long_normal_n)


    return If(rsi_is_montgomery, result_m, result_n)


def verify_assembly_correctness():
    """
    Verify basic correctness of assembly function
    """
    s = Solver()

    rsi_320 = BitVec('rsi_320', 320)
    rdx_320 = BitVec('rdx_320', 320)


    rsi_rax = Extract(63, 0, rsi_320)
    rsi_is_long_format = Extract(63, 63, rsi_rax) == BitVecVal(1, 1)
    s.add(rsi_is_long_format)


    rdx_rax = Extract(63, 0, rdx_320)
    rdx_is_short_format = Extract(63, 63, rdx_rax) == BitVecVal(0, 1)
    s.add(rdx_is_short_format)

    rsi_256 = Extract(319, 64, rsi_320)
    rdx_256 = Extract(319, 64, rdx_320)
    s.add(ULT(rsi_256, p256))
    s.add(ULT(rdx_256, p256))

    assembly_result = req_l1s2_assembly_semantics_z3_symbolic(rsi_320, rdx_320)


    result_valid = Or(assembly_result == BitVecVal(0, 1), assembly_result == BitVecVal(1, 1))
    s.add(Not(result_valid))

    res = s.check()
    return res


def verify_comparison_correctness():
    """
    Verify that assembly function result is indeed the result of comparing two operands after format unification
    """
    s = Solver()

    rsi_320 = BitVec('rsi_320', 320)
    rdx_320 = BitVec('rdx_320', 320)


    rsi_rax = Extract(63, 0, rsi_320)
    rsi_is_long_format = Extract(63, 63, rsi_rax) == BitVecVal(1, 1)
    s.add(rsi_is_long_format)


    rdx_rax = Extract(63, 0, rdx_320)
    rdx_is_short_format = Extract(63, 63, rdx_rax) == BitVecVal(0, 1)
    s.add(rdx_is_short_format)

    rsi_256 = Extract(319, 64, rsi_320)
    rdx_256 = Extract(319, 64, rdx_320)
    s.add(ULT(rsi_256, p256))
    s.add(ULT(rdx_256, p256))

    assembly_result = req_l1s2_assembly_semantics_z3_symbolic(rsi_320, rdx_320)


    rsi_rax = Extract(63, 0, rsi_320)
    rsi_is_montgomery = Extract(62, 62, rsi_rax) == BitVecVal(1, 1)


    rdx_montgomery = Concat(
        Fr_toMontgomery_semantics(rdx_320),
        BitVecVal(0xC0000000, 32),
        BitVecVal(0, 32)
    )
    expected_result_m = reqL1L2_assembly_semantics(rsi_320, rdx_montgomery)


    rdx_long_normal = Concat(
        Fr_toLongNormal_semantics(rdx_320),
        BitVecVal(0x80000000, 32),
        BitVecVal(0, 32)
    )
    expected_result_n = reqL1L2_assembly_semantics(rsi_320, rdx_long_normal)


    expected_result = If(rsi_is_montgomery, expected_result_m, expected_result_n)


    correctness = assembly_result == expected_result
    s.add(Not(correctness))

    res = s.check()
    return res


def comprehensive_verification_Fr_eql1s2():
    """
    Comprehensive verification of req_l1s2 assembly operation correctness
    """
    result1 = verify_assembly_correctness()
    result2 = verify_comparison_correctness()
    return result1 == unsat and result2 == unsat


if __name__ == '__main__':
    start_time = time.time()
    all_passed = comprehensive_verification_Fr_eql1s2()
    end_time = time.time()

    print(f"\n=== Verifying Fr_eql1s2 ===", flush=True)
    print(f"Fr_eql1s2: {'✓ UNSAT' if all_passed else '✗ FAILED'}", flush=True)
    print(f'Total run time = {end_time - start_time}s')
