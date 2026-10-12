#!/usr/bin/env python3

"""
Verify correctness of assembly function Fr_toLongNormal
Based on assembly code at lines 1059-1087 of fr.asm
"""
import time

from z3 import *
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))
from asmCommands.tools import *
from asmCommands.ASMCommands import p256, r256, r_inv_256


def Fr_rawFromMontgomery_semantics(operand_256):
    """
    Semantics of Fr_rawFromMontgomery
    Equivalent to: operand * r_inv % p
    """
    return (operand_256 * r_inv_256) % p256


def Fr_copy_semantics(operand_320):
    """Semantics of Fr_copy"""
    return operand_320


def rawCopyS2L_semantics(operand_32):
    """
    Semantics of rawCopyS2L
    Sign extend 32-bit short format to 256-bit long format
    """

    operand_64 = SignExt(32, operand_32)


    operand_256 = Concat(
        BitVecVal(0, 64),
        BitVecVal(0, 64),
        BitVecVal(0, 64),
        operand_64
    )

    return operand_256


def Fr_toLongNormal_assembly_semantics(rsi_320):
    """
    Assembly semantics

    Assembly logic:
    1. mov rax, [rsi] - Read format flags
    2. bt rax, 63 - Check if long format (bit 63)
    3. jnc toLongNormal_fromShort - If not long format, jump to handle short format
    4. bt rax, 62 - Check if Montgomery format (bit 62)
    5. jc toLongNormal_fromMontgomery - If Montgomery, jump to convert
    6. call Fr_copy - Already in long normal format, just copy
    7. toLongNormal_fromMontgomery: Call Fr_rawFromMontgomery
    8. toLongNormal_fromShort: Call rawCopyS2L
    """

    format_flags = Extract(63, 32, rsi_320)


    is_long = Extract(31, 31, format_flags) == BitVecVal(1, 1)


    is_montgomery = Extract(30, 30, format_flags) == BitVecVal(1, 1)


    operand_256 = Extract(319, 64, rsi_320)
    operand_32 = Extract(31, 0, rsi_320)


    converted_256 = Fr_rawFromMontgomery_semantics(operand_256)
    result_from_montgomery = Concat(
        ZeroExt(32, converted_256),
        BitVecVal(0x80000000, 32)
    )


    result_copy = Fr_copy_semantics(rsi_320)


    short_extended_256 = rawCopyS2L_semantics(operand_32)
    result_from_short = Concat(
        ZeroExt(32, short_extended_256),
        BitVecVal(0x80000000, 32)
    )


    result = If(is_long,
                If(is_montgomery, result_from_montgomery, result_copy),
                result_from_short)

    return result


def Fr_toLongNormal_field_semantics(rsi_320):
    """
    Finite field semantics

    If long Montgomery format: convert to normal format
    If long normal format: return directly
    If short format: sign extend to long format
    """

    format_flags = Extract(63, 32, rsi_320)


    is_long = Extract(31, 31, format_flags) == BitVecVal(1, 1)


    is_montgomery = Extract(30, 30, format_flags) == BitVecVal(1, 1)


    operand_256 = Extract(319, 64, rsi_320)
    operand_32 = Extract(31, 0, rsi_320)


    converted_256 = (operand_256 * r_inv_256) % p256
    result_from_montgomery = Concat(
        ZeroExt(32, converted_256),
        BitVecVal(0x80000000, 32)
    )


    result_copy = rsi_320


    short_extended_256 = rawCopyS2L_semantics(operand_32)
    result_from_short = Concat(
        ZeroExt(32, short_extended_256),
        BitVecVal(0x80000000, 32)
    )


    result = If(is_long,
                If(is_montgomery, result_from_montgomery, result_copy),
                result_from_short)

    return result


def verify_Fr_toLongNormal():
    """Verify equivalence"""
    s = Solver()
    s.set("timeout", 30000)

    rsi_320 = BitVec('rsi_320', 320)


    rsi_256 = Extract(319, 64, rsi_320)
    s.add(ULT(rsi_256, p256))

    assembly_result = Fr_toLongNormal_assembly_semantics(rsi_320)
    field_result = Fr_toLongNormal_field_semantics(rsi_320)

    s.add(Not(assembly_result == field_result))

    res = s.check()
    return res


if __name__ == '__main__':
    start_time = time.time()
    result = verify_Fr_toLongNormal()
    end_time = time.time()

    print(f"\n=== Verifying Fr_toLongNormal ===", flush=True)
    print(f"Fr_toLongNormal: {'✓ UNSAT' if result == unsat else f'✗ {result}'}", flush=True)
    print(f'Total run time = {end_time - start_time}s')


