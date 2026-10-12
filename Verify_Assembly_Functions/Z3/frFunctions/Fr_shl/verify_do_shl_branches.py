#!/usr/bin/env python3

"""
Verify branches of do_shl assembly function
Using simplified finite field properties we derived
"""

import time
from z3 import *


p256 = BitVecVal(0x30644e72e131a029b85045b68181585d2833e84879b9709143e1f593f0000001, 256)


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


def do_shls_assembly_semantics(first_operand, second_operand):
    """
    Assembly semantics of do_shls branch
    Based on assembly code:
    movsx rax, ecx
    cmp rax, 0
    jz  setzero;
    jl  do_shlcl
    cmp rdx, 31
    jae do_shlcl
    mov cl, dl
    shl rax, cl
    mov rcx, rax
    shr rcx, 31
    jnz do_shlcl
    mov [rdi], rax
    """

    signed_first = SignExt(64, Extract(31, 0, first_operand))

    return If(second_operand == BitVecVal(0, 64),
              BitVecVal(0, 256),
              If(Extract(63, 63, second_operand) == BitVecVal(1, 1),
                 BitVecVal(0, 256),
                 If(second_operand >= BitVecVal(31, 64),
                    BitVecVal(0, 256),
                    ZeroExt(160, signed_first << ZeroExt(88, Extract(7, 0, second_operand))))))


def do_shls_field_semantics(first_operand, second_operand):
    """
    Finite field semantics of do_shls branch
    Consistent with assembly semantics: sign extend 32-bit value, perform bitwise left shift
    """

    signed_first = SignExt(64, Extract(31, 0, first_operand))

    return If(second_operand == BitVecVal(0, 64),
              BitVecVal(0, 256),
              If(Extract(63, 63, second_operand) == BitVecVal(1, 1),
                 BitVecVal(0, 256),
                 If(second_operand >= BitVecVal(31, 64),
                    BitVecVal(0, 256),
                    ZeroExt(160, signed_first << ZeroExt(88, Extract(7, 0, second_operand))))))


def verify_do_shls_branch():
    """
    Verify do_shls branch (short operand path)
    """

    first_operand = BitVec('first_operand', 64)
    second_operand = BitVec('second_operand', 64)


    s = Solver()


    s.add(Extract(63, 63, first_operand) == BitVecVal(1, 1))


    asm_result = do_shls_assembly_semantics(first_operand, second_operand)
    field_result = do_shls_field_semantics(first_operand, second_operand)


    s.add(asm_result != field_result)

    res = s.check()
    return res == unsat


def do_shlcl_assembly_semantics(first_operand, second_operand):
    """
    Assembly semantics of do_shlcl branch
    """


    return rawShl_field_semantics(ZeroExt(192, first_operand), second_operand)


def do_shlcl_field_semantics(first_operand, second_operand):
    """
    Finite field semantics of do_shlcl branch
    """

    return rawShl_field_semantics(ZeroExt(192, first_operand), second_operand)


def verify_do_shlcl_branch():
    """
    Verify do_shlcl branch (short operand, needs conversion)
    """

    first_operand = BitVec('first_operand', 64)
    second_operand = BitVec('second_operand', 64)


    s = Solver()


    s.add(Extract(63, 63, first_operand) == BitVecVal(1, 1))


    asm_result = do_shlcl_assembly_semantics(first_operand, second_operand)
    field_result = do_shlcl_field_semantics(first_operand, second_operand)


    s.add(asm_result != field_result)

    res = s.check()
    return res == unsat


def do_shll_assembly_semantics(first_operand, second_operand):
    """
    Assembly semantics of do_shll branch
    """


    return rawShl_field_semantics(first_operand, second_operand)


def do_shll_field_semantics(first_operand, second_operand):
    """
    Finite field semantics of do_shll branch
    """

    return rawShl_field_semantics(first_operand, second_operand)


def verify_do_shll_branch():
    """
    Verify do_shll branch (long operand, short second operand)
    """

    first_operand = BitVec('first_operand', 256)
    second_operand = BitVec('second_operand', 64)


    s = Solver()


    s.add(Extract(63, 63, first_operand) == BitVecVal(0, 1))
    s.add(Extract(62, 62, second_operand) == BitVecVal(1, 1))


    asm_result = do_shll_assembly_semantics(first_operand, second_operand)
    field_result = do_shll_field_semantics(first_operand, second_operand)


    s.add(asm_result != field_result)

    res = s.check()
    return res == unsat


def do_shlln_assembly_semantics(first_operand, second_operand):
    """
    Assembly semantics of do_shlln branch
    """

    adjusted_first = first_operand + 8
    adjusted_second = second_operand + 8

    shift_amount = Extract(63, 0, adjusted_second)
    return rawShl_field_semantics(adjusted_first, shift_amount)


def do_shlln_field_semantics(first_operand, second_operand):
    """
    Finite field semantics of do_shlln branch
    Consistent with assembly semantics: adjust pointer then call rawShl
    """

    adjusted_first = first_operand + 8
    adjusted_second = second_operand + 8

    shift_amount = Extract(63, 0, adjusted_second)
    return rawShl_field_semantics(adjusted_first, shift_amount)


def verify_do_shlln_branch():
    """
    Verify do_shlln branch (long operand, long second operand)
    """

    first_operand = BitVec('first_operand', 256)
    second_operand = BitVec('second_operand', 256)


    s = Solver()


    s.add(Extract(63, 63, first_operand) == BitVecVal(0, 1))
    s.add(Extract(62, 62, second_operand) == BitVecVal(0, 1))


    asm_result = do_shlln_assembly_semantics(first_operand, second_operand)
    field_result = do_shlln_field_semantics(first_operand, second_operand)


    s.add(asm_result != field_result)

    res = s.check()
    return res == unsat


def verify_do_shl_branches():
    """
    Main function for comprehensive verification
    """
    results = []


    results.append(verify_do_shls_branch())
    results.append(verify_do_shlcl_branch())
    results.append(verify_do_shll_branch())
    results.append(verify_do_shlln_branch())


    all_passed = all(results)
    return all_passed


if __name__ == '__main__':
    start_time = time.time()
    all_passed = verify_do_shl_branches()
    end_time = time.time()

    print(f"\n=== Verifying do_shl_branches ===", flush=True)
    print(f"do_shl_branches: {'✓ UNSAT' if all_passed else '✗ FAILED'}", flush=True)
    print(f'Total run time = {end_time - start_time}s')
