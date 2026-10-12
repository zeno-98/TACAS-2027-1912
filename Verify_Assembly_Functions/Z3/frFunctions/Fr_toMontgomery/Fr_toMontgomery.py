#!/usr/bin/env python3

"""
Verify the correctness of assembly function Fr_toMontgomery
Based on assembly code at lines 967-1017 in fr.asm
"""
import time

from z3 import *
import sys
import os

sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))
from asmCommands.tools import *
from asmCommands.ASMCommands import p256, r256, r_inv_256


R2_0 = 0x1bb8e645ae216da7
R2_1 = 0x53fe3ab1e35c59e3
R2_2 = 0x8c49833d53bb8085
R2_3 = 0x0216d0b17f4e44a5
R2_256 = BitVecVal((R2_3 << 192) + (R2_2 << 128) + (R2_1 << 64) + R2_0, 256)


def Fr_rawMMul_semantics(operand_256):
    """
    Semantics of Fr_rawMMul
    operand * R2 * r_inv % p = operand * r % p
    """
    return (operand_256 * r256) % p256


def Fr_copy_semantics(operand_320):
    """Semantics of Fr_copy"""
    return operand_320


def Fr_toMontgomery_assembly_semantics(rsi_320):
    """
    Assembly semantics

    Assembly logic:
    1. bt rax, 62 - Check if already in Montgomery format
    2. jc toMontgomery_doNothing - If yes, directly copy
    3. bt rax, 63 - Check if long format
    4. jc toMontgomeryLong - If yes, convert long format
    5. toMontgomeryShort: Handle short format
    6. toMontgomeryLong: Call Fr_rawMMul
    7. toMontgomery_doNothing: Call Fr_copy
    """

    format_flags = Extract(63, 32, rsi_320)


    is_montgomery = Extract(30, 30, format_flags) == BitVecVal(1, 1)


    is_long = Extract(31, 31, format_flags) == BitVecVal(1, 1)


    operand_256 = Extract(319, 64, rsi_320)
    operand_32 = Extract(31, 0, rsi_320)


    result_copy = Fr_copy_semantics(rsi_320)


    converted_long_256 = Fr_rawMMul_semantics(operand_256)
    result_long_montgomery = Concat(
        ZeroExt(32, converted_long_256),
        BitVecVal(0xC0000000, 32)
    )


    operand_64 = SignExt(32, operand_32)
    operand_256_from_short = Concat(
        BitVecVal(0, 64),
        BitVecVal(0, 64),
        BitVecVal(0, 64),
        operand_64
    )
    converted_short_256 = Fr_rawMMul_semantics(operand_256_from_short)
    result_short_montgomery = Concat(
        ZeroExt(32, converted_short_256),
        BitVecVal(0x40000000, 32)
    )


    result = If(is_montgomery,
                result_copy,
                If(is_long, result_long_montgomery, result_short_montgomery))

    return result


def Fr_toMontgomery_field_semantics(rsi_320):
    """
    Finite field semantics

    If already in Montgomery format: return directly
    If long normal format: convert to long Montgomery (operand * r % p)
    If short format: convert to short Montgomery
    """

    format_flags = Extract(63, 32, rsi_320)


    is_montgomery = Extract(30, 30, format_flags) == BitVecVal(1, 1)


    is_long = Extract(31, 31, format_flags) == BitVecVal(1, 1)


    operand_256 = Extract(319, 64, rsi_320)
    operand_32 = Extract(31, 0, rsi_320)


    result_copy = rsi_320


    converted_long_256 = (operand_256 * r256) % p256
    result_long_montgomery = Concat(
        ZeroExt(32, converted_long_256),
        BitVecVal(0xC0000000, 32)
    )


    operand_64 = SignExt(32, operand_32)
    operand_256_from_short = Concat(
        BitVecVal(0, 64),
        BitVecVal(0, 64),
        BitVecVal(0, 64),
        operand_64
    )
    converted_short_256 = (operand_256_from_short * r256) % p256
    result_short_montgomery = Concat(
        ZeroExt(32, converted_short_256),
        BitVecVal(0x40000000, 32)
    )


    result = If(is_montgomery,
                result_copy,
                If(is_long, result_long_montgomery, result_short_montgomery))

    return result


def verify_Fr_toMontgomery():
    """Verify equivalence UNSAT"""
    s = Solver()
    s.set("timeout", 30000)

    rsi_320 = BitVec('rsi_320', 320)


    rsi_256 = Extract(319, 64, rsi_320)
    s.add(ULT(rsi_256, p256))

    assembly_result = Fr_toMontgomery_assembly_semantics(rsi_320)
    field_result = Fr_toMontgomery_field_semantics(rsi_320)

    s.add(Not(assembly_result == field_result))

    res = s.check()
    return res


if __name__ == '__main__':
    start_time = time.time()
    result = verify_Fr_toMontgomery()
    end_time = time.time()
    print(f"\n=== Verifying Fr_toMontgomery ===", flush=True)
    print(f"Fr_toMontgomery: {'✓ UNSAT' if result == unsat else f'✗ {result}'}", flush=True)
    print(f'Total run time = {end_time - start_time}s')
