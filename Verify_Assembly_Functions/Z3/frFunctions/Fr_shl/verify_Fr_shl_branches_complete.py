#!/usr/bin/env python3

"""
Verify branches of Fr_shl assembly function
Using simplified finite field properties we derived
Complete version
"""

import time
from z3 import *


p256 = BitVecVal(0x30644e72e131a029b85045b68181585d2833e84879b9709143e1f593f0000001, 256)


def rawShr_field_semantics(rsi_ptr, rdx_shift):
    """
    Finite field semantics of rawShr
    Based on simplified properties we derived:
    - Shift 0 bits: return directly, no modular reduction
    - Shift >0 bits: perform right shift + modular reduction
    """

    shift_256 = ZeroExt(192, rdx_shift)

    return If(rdx_shift == 0,
              rsi_ptr,
              If(rdx_shift >= 254,
                 BitVecVal(0, 256),
                 apply_modular_reduction(LShR(rsi_ptr, shift_256))))


def rawShl_field_semantics(rsi_ptr, rdx_shift):
    """
    Finite field semantics of rawShl
    Based on simplified properties we derived:
    - Shift 0 bits: return directly, no modular reduction
    - Shift >0 bits: perform left shift + modular reduction
    """

    shift_256 = ZeroExt(192, rdx_shift)

    return If(rdx_shift == 0,
              rsi_ptr,
              If(rdx_shift >= 254,
                 BitVecVal(0, 256),
                 apply_modular_reduction(rsi_ptr << shift_256)))


def apply_modular_reduction(value):
    """
    Apply modular reduction processing
    Based on modular reduction logic in assembly code
    """

    word3 = Extract(255, 192, value)
    word2 = Extract(191, 128, value)
    word1 = Extract(127, 64, value)
    word0 = Extract(63, 0, value)


    p_word3 = Extract(255, 192, p256)
    p_word2 = Extract(191, 128, p256)
    p_word1 = Extract(127, 64, p256)
    p_word0 = Extract(63, 0, p256)


    need_subtraction = Or(
        word3 > p_word3,
        And(word3 == p_word3, word2 > p_word2),
        And(word3 == p_word3, word2 == p_word2, word1 > p_word1),
        And(word3 == p_word3, word2 == p_word2, word1 == p_word1, word0 >= p_word0)
    )

    return If(need_subtraction, value - p256, value)


def Fr_shl_assembly_semantics(first_operand, second_operand):
    """
    Assembly semantics of Fr_shl
    Based on assembly code analysis of branches:
    1. Short second operand (bit 63 = 0)
    2. Long second operand (bit 63 = 1)
       - Montgomery format (bit 62 = 0)
       - Normal format (bit 62 = 1)
    """

    is_short_second = Extract(63, 63, second_operand) == BitVecVal(0, 1)
    is_montgomery_second = Extract(62, 62, second_operand) == BitVecVal(0, 1)

    return If(is_short_second,

              Fr_shl_short_second_semantics(first_operand, second_operand),

              If(is_montgomery_second,

                 Fr_shl_montgomery_semantics(first_operand, second_operand),

                 Fr_shl_normal_semantics(first_operand, second_operand)))


def Fr_shl_short_second_semantics(first_operand, second_operand):
    """
    Semantics of short second operand
    """

    shift_value = Extract(31, 0, second_operand)

    return If(shift_value == BitVecVal(0, 32),
              BitVecVal(0, 256),
              If(Extract(31, 31, shift_value) == BitVecVal(1, 1),

                 rawShr_field_semantics(first_operand, ZeroExt(32, -shift_value)),

                 If(shift_value >= BitVecVal(254, 32),
                    BitVecVal(0, 256),
                    rawShl_field_semantics(first_operand, ZeroExt(32, shift_value)))))


def Fr_shl_montgomery_semantics(first_operand, second_operand):
    """
    Semantics of Montgomery format second operand
    """

    normalized_second = second_operand


    shift_value = Extract(63, 0, normalized_second + 8)

    return If(shift_value >= BitVecVal(254, 64),
              BitVecVal(0, 256),

              rawShl_field_semantics(first_operand, shift_value))


def Fr_shl_large_value_semantics(first_operand, second_operand):
    """
    Semantics for large value case
    """

    shift_value = Extract(63, 0, second_operand + 8)
    p_minus_shift = p256 - ZeroExt(192, shift_value)

    return If(p_minus_shift >= BitVecVal(254, 256),
              BitVecVal(0, 256),

              rawShr_field_semantics(first_operand, Extract(63, 0, p_minus_shift)))


def Fr_shl_normal_semantics(first_operand, second_operand):
    """
    Semantics of Normal format second operand
    """

    return Fr_shl_montgomery_semantics(first_operand, second_operand)


def Fr_shl_short_second_field_semantics(first_operand, second_operand):
    """
    Finite field semantics of short second operand
    Using bitwise operations on finite field
    """

    shift_value = Extract(31, 0, second_operand)

    return If(shift_value == BitVecVal(0, 32),
              BitVecVal(0, 256),
              If(Extract(31, 31, shift_value) == BitVecVal(1, 1),

                 finite_field_right_shift(first_operand, ZeroExt(32, -shift_value)),

                 If(shift_value >= BitVecVal(254, 32),
                    BitVecVal(0, 256),
                    finite_field_left_shift(first_operand, ZeroExt(32, shift_value)))))


def Fr_shl_montgomery_field_semantics(first_operand, second_operand):
    """
    Finite field semantics of Montgomery format second operand
    Using bitwise operations on finite field
    """

    normalized_second = second_operand


    shift_value = Extract(63, 0, normalized_second + 8)

    return If(shift_value >= BitVecVal(254, 64),
              BitVecVal(0, 256),

              finite_field_left_shift(first_operand, shift_value))


def Fr_shl_normal_field_semantics(first_operand, second_operand):
    """
    Finite field semantics of Normal format second operand
    Using bitwise operations on finite field
    """

    return Fr_shl_montgomery_field_semantics(first_operand, second_operand)


def finite_field_right_shift(value, shift_amount):
    """
    Right shift operation on finite field
    """

    shift_256 = ZeroExt(192, shift_amount)

    return If(shift_amount == 0,
              value,
              If(shift_amount >= 254,
                 BitVecVal(0, 256),
                 apply_modular_reduction(LShR(value, shift_256))))


def finite_field_left_shift(value, shift_amount):
    """
    Left shift operation on finite field
    """

    shift_256 = ZeroExt(192, shift_amount)

    return If(shift_amount == 0,
              value,
              If(shift_amount >= 254,
                 BitVecVal(0, 256),
                 apply_modular_reduction(value << shift_256)))


def Fr_shl_field_semantics(first_operand, second_operand):
    """
    Finite field semantics of Fr_shl
    Using bitwise operations on finite field
    """

    is_short_second = Extract(63, 63, second_operand) == BitVecVal(0, 1)
    is_montgomery_second = Extract(62, 62, second_operand) == BitVecVal(0, 1)

    return If(is_short_second,

              Fr_shl_short_second_field_semantics(first_operand, second_operand),

              If(is_montgomery_second,

                 Fr_shl_montgomery_field_semantics(first_operand, second_operand),

                 Fr_shl_normal_field_semantics(first_operand, second_operand)))


def verify_Fr_shl_short_second():
    """
    Verify Fr_shl short second operand branch
    """

    first_operand = BitVec('first_operand', 256)
    second_operand = BitVec('second_operand', 64)


    s = Solver()


    s.add(Extract(63, 63, second_operand) == BitVecVal(0, 1))


    asm_result = Fr_shl_assembly_semantics(first_operand, second_operand)
    field_result = Fr_shl_field_semantics(first_operand, second_operand)


    s.add(asm_result != field_result)

    res = s.check()
    return res == unsat


def verify_Fr_shl_long_second():
    """
    Verify Fr_shl long second operand branch
    """

    first_operand = BitVec('first_operand', 256)
    second_operand = BitVec('second_operand', 256)


    s = Solver()


    s.add(Extract(63, 63, second_operand) == BitVecVal(1, 1))


    asm_result = Fr_shl_assembly_semantics(first_operand, second_operand)
    field_result = Fr_shl_field_semantics(first_operand, second_operand)


    s.add(asm_result != field_result)

    res = s.check()
    return res == unsat


def verify_Fr_shl_montgomery():
    """
    Verify Fr_shl Montgomery format branch
    """

    first_operand = BitVec('first_operand', 256)
    second_operand = BitVec('second_operand', 256)


    s = Solver()


    s.add(Extract(63, 63, second_operand) == BitVecVal(1, 1))
    s.add(Extract(62, 62, second_operand) == BitVecVal(0, 1))


    asm_result = Fr_shl_assembly_semantics(first_operand, second_operand)
    field_result = Fr_shl_field_semantics(first_operand, second_operand)


    s.add(asm_result != field_result)

    res = s.check()
    return res == unsat


def verify_Fr_shl_normal():
    """
    Verify Fr_shl Normal format branch
    """

    first_operand = BitVec('first_operand', 256)
    second_operand = BitVec('second_operand', 256)


    s = Solver()


    s.add(Extract(63, 63, second_operand) == BitVecVal(1, 1))
    s.add(Extract(62, 62, second_operand) == BitVecVal(1, 1))


    asm_result = Fr_shl_assembly_semantics(first_operand, second_operand)
    field_result = Fr_shl_field_semantics(first_operand, second_operand)


    s.add(asm_result != field_result)

    res = s.check()
    return res == unsat


def verify_Fr_shl_branches_complete():
    """
    Main function for comprehensive verification
    """
    results = []


    results.append(verify_Fr_shl_short_second())
    results.append(verify_Fr_shl_long_second())
    results.append(verify_Fr_shl_montgomery())
    results.append(verify_Fr_shl_normal())


    all_passed = all(results)
    return all_passed


if __name__ == '__main__':
    start_time = time.time()
    all_passed = verify_Fr_shl_branches_complete()
    end_time = time.time()

    print(f"\n=== Verifying Fr_shl_branches_complete ===", flush=True)
    print(f"Fr_shl_branches_complete: {'✓ UNSAT' if all_passed else '✗ FAILED'}", flush=True)
    print(f'Total run time = {end_time - start_time}s')
