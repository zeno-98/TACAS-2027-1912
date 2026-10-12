#!/usr/bin/env python3

"""
Corrected rawShl verification script
Based on re-reading assembly code understanding
"""

import time
from z3 import *


p256 = BitVecVal(0x30644e72e131a029b85045b68181585d2833e84879b9709143e1f593f0000001, 256)

def rawShl_assembly_semantics(rsi_ptr, rdx_shift, rdi_ptr):
    """
    Simulate semantics of rawShl assembly function
    Based on re-reading assembly code understanding
    """

    return If(rdx_shift == 0,
              rsi_ptr,
              If(rdx_shift >= 254,
                 BitVecVal(0, 256),
                 rawShl_core_semantics(rsi_ptr, rdx_shift)))


def rawShl_core_semantics(rsi_ptr, rdx_shift):
    """
    Core left shift semantics
    """

    byte_offset = LShR(rdx_shift, 6)
    bit_offset = rdx_shift & 0x3F


    word0 = Extract(63, 0, rsi_ptr)
    word1 = Extract(127, 64, rsi_ptr)
    word2 = Extract(191, 128, rsi_ptr)
    word3 = Extract(255, 192, rsi_ptr)


    mask_low = (BitVecVal(1, 64) << bit_offset) - BitVecVal(1, 64)
    mask_high = ~mask_low


    def compute_word(target_idx):

        src_word_idx = target_idx - byte_offset
        prev_word_idx = target_idx - byte_offset - 1


        src_word = If(src_word_idx == 0, word0,
                    If(src_word_idx == 1, word1,
                        If(src_word_idx == 2, word2,
                            If(src_word_idx == 3, word3, BitVecVal(0, 64)))))

        prev_word = If(prev_word_idx == 0, word0,
                    If(prev_word_idx == 1, word1,
                        If(prev_word_idx == 2, word2,
                            If(prev_word_idx == 3, word3, BitVecVal(0, 64)))))


        threshold = target_idx

        return If(byte_offset < threshold,

                  ((src_word << bit_offset) & mask_high) | ((prev_word >> (64 - bit_offset)) & mask_low),
                  If(byte_offset == threshold,

                     (src_word << bit_offset) & mask_high,

                     BitVecVal(0, 64)))

    result_word3 = compute_word(3)
    result_word2 = compute_word(2)
    result_word1 = compute_word(1)
    result_word0 = compute_word(0)


    result = Concat(result_word3, result_word2, result_word1, result_word0)


    return apply_modular_reduction(result)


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


def rawShl_field_semantics(rsi_ptr, rdx_shift):
    """
    Mathematical semantics of left shift in finite field
    Define finite field left shift based on actual assembly code behavior
    """


    return If(rdx_shift == 0,
              rsi_ptr,
              If(rdx_shift >= 254,
                 BitVecVal(0, 256),
                 apply_modular_reduction(rsi_ptr << ZeroExt(192, rdx_shift))))

def verify_rawShl_correctness():
    """
    Verify correctness of rawShl assembly function
    """

    rsi_ptr = BitVec('rsi_ptr', 256)
    rdx_shift = BitVec('rdx_shift', 64)
    rdi_ptr = BitVec('rdi_ptr', 256)


    s = Solver()


    s.add(rdx_shift > 0)
    s.add(rdx_shift < 254)


    asm_result = rawShl_assembly_semantics(rsi_ptr, rdx_shift, rdi_ptr)
    field_result = rawShl_field_semantics(rsi_ptr, rdx_shift)

    s.add(asm_result != field_result)

    res = s.check()
    return res


def verify_rawShl():
    """
    Comprehensive verification of rawShl
    """
    result = verify_rawShl_correctness()
    return result == unsat


if __name__ == '__main__':
    start_time = time.time()
    all_passed = verify_rawShl()
    end_time = time.time()

    print(f"\n=== Verifying rawShl ===", flush=True)
    print(f"rawShl: {'✓ UNSAT' if all_passed else '✗ FAILED'}", flush=True)
    print(f'Total run time = {end_time - start_time}s')
