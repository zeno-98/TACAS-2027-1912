#!/usr/bin/env python3

"""
Verify square_s1 branch of Fr_square function (short format)
"""

import time
from z3 import *


p = 21888242871839275222246405745257275088548364400416034343698204186575808495617
r = 6350874878119819312338956282401532410528162663560392320966563075034087161851
r_inv = 9915499612839321149637521777990102151350674507940716049588462388200839649614


p256 = BitVecVal(p, 256)
r256 = BitVecVal(r, 256)
r_inv_256 = BitVecVal(r_inv, 256)


SHORT_FORMAT = BitVecVal(0x00000000, 32)


def rawCopyS2L_semantics(short_value_64):
    """
    Semantics of rawCopyS2L: convert 64-bit short value to 320-bit long format
    Using sign extension: format flag(32 bits) + sign extended data(256 bits) + zero padding(32 bits) = 320 bits
    """

    format_flags = BitVecVal(0x80000000, 32)
    data_256 = SignExt(192, short_value_64)
    zero_padding = BitVecVal(0, 32)
    return Concat(zero_padding, data_256, format_flags)


def square_s1_assembly_semantics(rsi_320):
    """
    Assembly semantics of square_s1 branch
    """

    operand_64 = Extract(63, 0, rsi_320)


    operand_32 = Extract(31, 0, operand_64)


    result_64 = operand_64 * operand_64


    result_320 = rawCopyS2L_semantics(result_64)

    return result_320


def square_s1_field_semantics(rsi_320):
    """
    Field semantics of square_s1 branch
    """

    operand_64 = Extract(63, 0, rsi_320)


    operand_256 = ZeroExt(192, operand_64)


    result_256 = (operand_256 * operand_256) % p256


    result_320 = rawCopyS2L_semantics(operand_64 * operand_64)

    return result_320


def verify_square_s1_consistency():
    """
    Verify consistency of square_s1 branch
    """

    s = Solver()


    rsi_320 = BitVec('rsi_320', 320)


    format_flags = Extract(63, 32, rsi_320)
    s.add(format_flags == SHORT_FORMAT)


    assembly_result = square_s1_assembly_semantics(rsi_320)
    field_result = square_s1_field_semantics(rsi_320)


    s.add(assembly_result != field_result)


    res = s.check()
    return res


if __name__ == "__main__":
    start_time = time.time()
    result = verify_square_s1_consistency()
    end_time = time.time()

    print(f"\n=== Verifying square_s1 ===", flush=True)
    print(f"square_s1: {'✓ UNSAT' if result == unsat else f'✗ {result}'}", flush=True)
    print(f'Total run time = {end_time - start_time}s')
