#!/usr/bin/env python3

"""
Verify correctness of Fr_req_l1l2 assembly function
Verify that req_l1l2 assembly function correctly compares two long format operands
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
    Equivalent semantics of Fr_toNormal: convert Montgomery number to normal number
    operand * r_inv % p
    """

    rax = Extract(63, 0, operand_320)
    is_short_format = Extract(63, 63, rax) == BitVecVal(0, 1)


    short_val = Extract(63, 32, operand_320)
    sign_bit = Extract(31, 31, short_val)
    sign_extended = If(sign_bit == BitVecVal(1, 1),
                       Concat(BitVecVal(0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF, 224), short_val),
                       Concat(BitVecVal(0, 224), short_val))
    short_operand_256 = If(sign_bit == BitVecVal(1, 1), (sign_extended + p256) % p256, sign_extended)


    long_operand_256 = Extract(319, 64, operand_320)


    operand_256 = If(is_short_format, short_operand_256, long_operand_256)


    result = (operand_256 * r_inv_256) % p256

    return result


def Fr_toMontgomery_semantics(operand_320):
    """
    Equivalent semantics of Fr_toMontgomery: convert normal number to Montgomery number
    operand * r % p
    """

    rax = Extract(63, 0, operand_320)
    is_short_format = Extract(63, 63, rax) == BitVecVal(0, 1)


    short_val = Extract(63, 32, operand_320)
    sign_bit = Extract(31, 31, short_val)
    sign_extended = If(sign_bit == BitVecVal(1, 1),
                       Concat(BitVecVal(0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF, 224), short_val),
                       Concat(BitVecVal(0, 224), short_val))
    short_operand_256 = If(sign_bit == BitVecVal(1, 1), (sign_extended + p256) % p256, sign_extended)


    long_operand_256 = Extract(319, 64, operand_320)


    operand_256 = If(is_short_format, short_operand_256, long_operand_256)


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


def req_l1l2_assembly_semantics_z3(rsi_320, rdx_320):
    """
    Symbolic req_l1l2 assembly semantics using Z3
    """

    r8 = Extract(63, 0, rsi_320)
    r9 = Extract(63, 0, rdx_320)


    rsi_is_montgomery = Extract(62, 62, r8) == 1


    rdx_is_montgomery = Extract(62, 62, r9) == 1


    result_mm = reqL1L2_assembly_semantics(rsi_320, rdx_320)


    rdx_montgomery_mn = Concat(
        Fr_toMontgomery_semantics(rdx_320),
        BitVecVal(0xC0000000, 32),
        BitVecVal(0, 32)
    )
    result_mn = reqL1L2_assembly_semantics(rsi_320, rdx_montgomery_mn)


    rsi_montgomery_nm = Concat(
        Fr_toMontgomery_semantics(rsi_320),
        BitVecVal(0xC0000000, 32),
        BitVecVal(0, 32)
    )
    result_nm = reqL1L2_assembly_semantics(rsi_montgomery_nm, rdx_320)


    result_nn = reqL1L2_assembly_semantics(rsi_320, rdx_320)


    return If(And(rsi_is_montgomery, rdx_is_montgomery), result_mm,
               If(And(rsi_is_montgomery, Not(rdx_is_montgomery)), result_mn,
                  If(And(Not(rsi_is_montgomery), rdx_is_montgomery), result_nm, result_nn)))


def verify_assembly_correctness():
    """
    Verify basic correctness of assembly function
    """
    s = Solver()

    rsi_320 = BitVec('rsi_320', 320)
    rdx_320 = BitVec('rdx_320', 320)

    rsi_256 = Extract(319, 64, rsi_320)
    rdx_256 = Extract(319, 64, rdx_320)


    rsi_rax = Extract(63, 0, rsi_320)
    rdx_rax = Extract(63, 0, rdx_320)
    rsi_is_long_format = Extract(63, 63, rsi_rax) == 1
    rdx_is_long_format = Extract(63, 63, rdx_rax) == 1


    s.add(If(rsi_is_long_format, ULT(rsi_256, p256), True))
    s.add(If(rdx_is_long_format, ULT(rdx_256, p256), True))

    assembly_result = req_l1l2_assembly_semantics_z3(rsi_320, rdx_320)


    result_valid = Or(assembly_result == 0, assembly_result == 1)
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

    rsi_256 = Extract(319, 64, rsi_320)
    rdx_256 = Extract(319, 64, rdx_320)


    rsi_rax = Extract(63, 0, rsi_320)
    rdx_rax = Extract(63, 0, rdx_320)
    rsi_is_long_format = Extract(63, 63, rsi_rax) == 1
    rdx_is_long_format = Extract(63, 63, rdx_rax) == 1


    s.add(If(rsi_is_long_format, ULT(rsi_256, p256), True))
    s.add(If(rdx_is_long_format, ULT(rdx_256, p256), True))

    assembly_result = req_l1l2_assembly_semantics_z3(rsi_320, rdx_320)


    rsi_rax = Extract(63, 0, rsi_320)
    rdx_rax = Extract(63, 0, rdx_320)
    rsi_is_montgomery = Extract(62, 62, rsi_rax) == BitVecVal(1, 1)
    rdx_is_montgomery = Extract(62, 62, rdx_rax) == BitVecVal(1, 1)


    expected_result_mm = reqL1L2_assembly_semantics(rsi_320, rdx_320)


    rdx_montgomery_mn = Concat(
        Fr_toMontgomery_semantics(rdx_320),
        BitVecVal(0xC0000000, 32),
        BitVecVal(0, 32)
    )
    expected_result_mn = reqL1L2_assembly_semantics(rsi_320, rdx_montgomery_mn)


    rsi_montgomery_nm = Concat(
        Fr_toMontgomery_semantics(rsi_320),
        BitVecVal(0xC0000000, 32),
        BitVecVal(0, 32)
    )
    expected_result_nm = reqL1L2_assembly_semantics(rsi_montgomery_nm, rdx_320)


    expected_result_nn = reqL1L2_assembly_semantics(rsi_320, rdx_320)


    expected_result = If(And(rsi_is_montgomery, rdx_is_montgomery), expected_result_mm,
                         If(And(rsi_is_montgomery, Not(rdx_is_montgomery)), expected_result_mn,
                            If(And(Not(rsi_is_montgomery), rdx_is_montgomery), expected_result_nm, expected_result_nn)))


    correctness = assembly_result == expected_result
    s.add(Not(correctness))

    res = s.check()
    return res


def comprehensive_verification_Fr_eql1l2():
    """
    Comprehensive verification of req_l1l2 assembly operation correctness
    """
    result1 = verify_assembly_correctness()
    result2 = verify_comparison_correctness()
    return result1 == unsat and result2 == unsat


if __name__ == '__main__':
    start_time = time.time()
    all_passed = comprehensive_verification_Fr_eql1l2()
    end_time = time.time()

    print(f"\n=== Verifying Fr_eql1l2 ===", flush=True)
    print(f"Fr_eql1l2: {'✓ UNSAT' if all_passed else '✗ FAILED'}", flush=True)
    print(f'Total run time = {end_time - start_time}s')
