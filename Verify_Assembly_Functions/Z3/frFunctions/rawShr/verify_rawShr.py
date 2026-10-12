#!/usr/bin/env python3

"""
Verify correctness of assembly function rawShr
Based on assembly code at lines 6546-6732 of fr.asm
rawShr implements right shift operation on finite field
"""

import time
from z3 import *
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))
from asmCommands.tools import *
from asmCommands.ASMCommands import p256


def rawShr_assembly_semantics(rsi_ptr, rdx_shift, rdi_ptr):
    """
    Semantics of rawShr assembly function
    Based on assembly code at lines 6546-6732 of fr.asm

    Parameters:
    - rsi_ptr: Source data pointer (256 bits)
    - rdx_shift: Right shift amount (64 bits)
    - rdi_ptr: Destination data pointer (256 bits)

    Returns: 256-bit result

    Assembly logic analysis:
    1. If rdx == 0: call Fr_rawCopy (copy)
    2. If rdx >= 254: call Fr_rawZero (zero)
    3. Otherwise execute right shift operation
    """


    byte_offset = LShR(rdx_shift, 6)
    bit_offset = rdx_shift & 0x3F


    result = If(rdx_shift == 0,
                rsi_ptr,
                If(rdx_shift >= 254,
                   BitVecVal(0, 256),
                   If(bit_offset == 0,
                      rawShr_aligned_semantics(rsi_ptr, byte_offset),
                      rawShr_unaligned_semantics(rsi_ptr, byte_offset, bit_offset))))

    return result


def rawShr_aligned_semantics(rsi_ptr, byte_offset):
    """
    Semantics of aligned right shift (rawShr_aligned)
    When bit offset is 0, only need to move bytes
    """

    word3 = Extract(255, 192, rsi_ptr)
    word2 = Extract(191, 128, rsi_ptr)
    word1 = Extract(127, 64, rsi_ptr)
    word0 = Extract(63, 0, rsi_ptr)


    result_word0 = If(byte_offset <= 3,
                     If(byte_offset == 0, word0,
                        If(byte_offset == 1, word1,
                           If(byte_offset == 2, word2, word3))),
                     BitVecVal(0, 64))

    result_word1 = If(byte_offset <= 2,
                     If(byte_offset == 0, word1,
                        If(byte_offset == 1, word2, word3)),
                     BitVecVal(0, 64))

    result_word2 = If(byte_offset <= 1,
                     If(byte_offset == 0, word2, word3),
                     BitVecVal(0, 64))

    result_word3 = If(byte_offset == 0, word3, BitVecVal(0, 64))


    return Concat(result_word3, result_word2, result_word1, result_word0)


def rawShr_unaligned_semantics(rsi_ptr, byte_offset, bit_offset):
    """
    Semantics of unaligned right shift (rawShr_nz)
    When bit offset is not 0, need to handle cross-word boundary shifts

    Based on assembly code analysis:
    - mov ch, 64; sub ch, cl  -> ch = 64 - cl
    - rol cx, 8; shl r9, cl   -> r9 = 1 << (64 - cl)
    - sub r9, 1               -> r9 = (1 << (64 - cl)) - 1
    - not r10                  -> r10 = ~r9
    """

    word3 = Extract(255, 192, rsi_ptr)
    word2 = Extract(191, 128, rsi_ptr)
    word1 = Extract(127, 64, rsi_ptr)
    word0 = Extract(63, 0, rsi_ptr)


    mask_low = (BitVecVal(1, 64) << (64 - bit_offset)) - BitVecVal(1, 64)
    mask_high = ~mask_low


    def compute_word(target_idx):
        threshold = 4 - target_idx


        src_idx = byte_offset + target_idx
        next_idx = byte_offset + target_idx + 1


        src_word = If(src_idx == 0, word0,
                     If(src_idx == 1, word1,
                        If(src_idx == 2, word2,
                           If(src_idx == 3, word3, BitVecVal(0, 64)))))

        next_word = If(next_idx == 0, word0,
                      If(next_idx == 1, word1,
                         If(next_idx == 2, word2,
                            If(next_idx == 3, word3, BitVecVal(0, 64)))))


        return If(byte_offset < threshold,

                  ((src_word >> bit_offset) & mask_low) | ((next_word << (64 - bit_offset)) & mask_high),
                  If(byte_offset == threshold,

                     (src_word >> bit_offset) & mask_low,

                     BitVecVal(0, 64)))

    result_word0 = compute_word(0)
    result_word1 = compute_word(1)
    result_word2 = compute_word(2)
    result_word3 = compute_word(3)


    return Concat(result_word3, result_word2, result_word1, result_word0)


def rawShr_field_semantics(rsi_ptr, rdx_shift):
    """
    Mathematical semantics of right shift in finite field
    In finite field, right shift operation is simple bitwise operation, no modular reduction needed
    """


    shift_256 = ZeroExt(192, rdx_shift)


    result = If(rdx_shift == 0,
                rsi_ptr,
                If(rdx_shift >= 254,
                   BitVecVal(0, 256),
                   LShR(rsi_ptr, shift_256)))

    return result


def verify_rawShr_correctness():
    """
    Verify correctness of rawShr assembly function
    """
    s = Solver()


    rsi_ptr = BitVec('rsi_ptr', 256)
    rdx_shift = BitVec('rdx_shift', 64)


    assembly_result = rawShr_assembly_semantics(rsi_ptr, rdx_shift, None)


    field_result = rawShr_field_semantics(rsi_ptr, rdx_shift)


    consistency = assembly_result == field_result
    s.add(Not(consistency))

    res = s.check()
    return res


def verify_rawShr():
    """
    Comprehensive verification of rawShr
    """
    result = verify_rawShr_correctness()
    return result == unsat


if __name__ == '__main__':
    start_time = time.time()
    all_passed = verify_rawShr()
    end_time = time.time()

    print(f"\n=== Verifying rawShr ===", flush=True)
    print(f"rawShr: {'✓ UNSAT' if all_passed else '✗ FAILED'}", flush=True)
    print(f'Total run time = {end_time - start_time}s')
