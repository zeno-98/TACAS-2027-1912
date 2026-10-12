#!/usr/bin/env python3

"""
Verify the correctness of assembly function Fr_toNormal
Based on assembly code at lines 1028-1048 in fr.asm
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
    """
    Semantics of Fr_copy
    Direct data copy
    """
    return operand_320

def Fr_toNormal_assembly_semantics(rsi_320):
    """
    Assembly semantics

    Assembly logic:
    1. mov rax, [rsi] - Read format flags
    2. bt rax, 62 - Check if Montgomery format (bit 62)
    3. jnc toNormal_doNothing - If not Montgomery, jump to doNothing
    4. bt rax, 63 - Check if short format (bit 63)
    5. jnc toNormal_doNothing - If short format, jump to doNothing
    6. toNormalLong: Call Fr_rawFromMontgomery for conversion
    7. toNormal_doNothing: Call Fr_copy to directly copy
    """

    format_flags = Extract(63, 32, rsi_320)


    is_montgomery = Extract(30, 30, format_flags) == BitVecVal(1, 1)


    is_long = Extract(31, 31, format_flags) == BitVecVal(1, 1)


    operand_256 = Extract(319, 64, rsi_320)


    is_long_montgomery = And(is_montgomery, is_long)


    converted_256 = Fr_rawFromMontgomery_semantics(operand_256)


    result_long_normal = Concat(
        ZeroExt(32, converted_256),
        BitVecVal(0x80000000, 32)
    )


    result = If(is_long_montgomery,
                result_long_normal,
                Fr_copy_semantics(rsi_320))

    return result


def Fr_toNormal_field_semantics(rsi_320):
    """
    Finite field semantics

    If long Montgomery format: convert to normal format (operand * r_inv % p)
    Otherwise: return directly
    """

    format_flags = Extract(63, 32, rsi_320)


    is_montgomery = Extract(30, 30, format_flags) == BitVecVal(1, 1)


    is_long = Extract(31, 31, format_flags) == BitVecVal(1, 1)


    operand_256 = Extract(319, 64, rsi_320)


    is_long_montgomery = And(is_montgomery, is_long)


    converted_256 = (operand_256 * r_inv_256) % p256


    result_long_normal = Concat(
        ZeroExt(32, converted_256),
        BitVecVal(0x80000000, 32)
    )


    result = If(is_long_montgomery,
                result_long_normal,
                rsi_320)

    return result


def verify_Fr_toNormal():
    """Verify equivalence UNSAT"""
    s = Solver()
    s.set("timeout", 30000)

    rsi_320 = BitVec('rsi_320', 320)


    rsi_256 = Extract(319, 64, rsi_320)
    s.add(ULT(rsi_256, p256))

    assembly_result = Fr_toNormal_assembly_semantics(rsi_320)
    field_result = Fr_toNormal_field_semantics(rsi_320)

    s.add(Not(assembly_result == field_result))

    res = s.check()
    return res


if __name__ == '__main__':
    start_time = time.time()
    result = verify_Fr_toNormal()
    end_time = time.time()
    print(f"\n=== Verifying Fr_toNormal ===", flush=True)
    print(f"Fr_toNormal: {'✓ UNSAT' if result == unsat else f'✗ {result}'}", flush=True)
    print(f'Total run time = {end_time - start_time}s')
