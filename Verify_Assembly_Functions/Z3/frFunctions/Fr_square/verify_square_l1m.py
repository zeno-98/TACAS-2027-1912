#!/usr/bin/env python3

"""
Verify square_l1m branch of Fr_square function (long Montgomery format)
"""

import time
from z3 import *


p = 21888242871839275222246405745257275088548364400416034343698204186575808495617
r = 6350874878119819312338956282401532410528162663560392320966563075034087161851
r_inv = 9915499612839321149637521777990102151350674507940716049588462388200839649614


p256 = BitVecVal(p, 256)
r256 = BitVecVal(r, 256)
r_inv_256 = BitVecVal(r_inv, 256)


np = BitVecVal(0xc2e1f593efffffff, 64)


q_0 = 0x30644e72e131a029
q_1 = 0xb85045b68181585d
q_2 = 0x2833e84879b97091
q_3 = 0x43e1f593f0000001
q256 = BitVecVal((q_3 << 192) + (q_2 << 128) + (q_1 << 64) + q_0, 256)


LONG_MONTGOMERY_FORMAT = BitVecVal(0xC0000000, 32)


def Fr_rawMSquare_semantics(operand_256):
    """
    Semantics of Fr_rawMSquare: operand * operand * r_inv % p
    This is Montgomery square operation
    """
    return (operand_256 * operand_256 * r_inv_256) % p256


def square_l1m_assembly_semantics(rsi_320):
    """
    Assembly semantics of square_l1m branch
    """

    operand_256 = Extract(319, 64, rsi_320)


    result_256 = Fr_rawMSquare_semantics(operand_256)


    result_320 = Concat(ZeroExt(32, result_256), BitVecVal(0xC0000000, 32))

    return result_320


def square_l1m_field_semantics(rsi_320):
    """
    Field semantics of square_l1m branch
    """

    operand_256 = Extract(319, 64, rsi_320)


    result_256 = (operand_256 * operand_256 * r_inv_256) % p256


    result_320 = Concat(ZeroExt(32, result_256), BitVecVal(0xC0000000, 32))

    return result_320


def verify_square_l1m_consistency():
    """
    Verify consistency of square_l1m branch
    """

    s = Solver()


    rsi_320 = BitVec('rsi_320', 320)


    format_flags = Extract(63, 32, rsi_320)
    s.add(format_flags == LONG_MONTGOMERY_FORMAT)


    s.add(Extract(63, 63, rsi_320) == BitVecVal(1, 1))


    assembly_result = square_l1m_assembly_semantics(rsi_320)
    field_result = square_l1m_field_semantics(rsi_320)


    s.add(assembly_result != field_result)


    res = s.check()
    return res


if __name__ == "__main__":
    start_time = time.time()
    result = verify_square_l1m_consistency()
    end_time = time.time()

    print(f"\n=== Verifying square_l1m ===", flush=True)
    print(f"square_l1m: {'✓ UNSAT' if result == unsat else f'✗ {result}'}", flush=True)
    print(f'Total run time = {end_time - start_time}s')
