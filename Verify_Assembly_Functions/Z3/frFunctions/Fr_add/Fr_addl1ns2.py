#!/usr/bin/env python3

"""
Verify correctness of assembly function Fr_addl1ns2
Long normal format + Short format = Long normal format
"""

import time
from z3 import *
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))
from asmCommands.tools import *
from asmCommands.ASMCommands import p256


def Fr_addl1ns2_assembly_semantics(rsi, ecx):
    """Assembly semantics"""

    rdx_64 = SignExt(32, ecx)


    rdx_256 = ZeroExt(192, rdx_64)


    raw_sum = rsi + rdx_256
    lt = ULT(raw_sum, p256)
    field_result = If(lt, raw_sum, raw_sum - p256)

    result = Concat(
        Extract(255, 192, field_result),
        Extract(191, 128, field_result),
        Extract(127, 64, field_result),
        Extract(63, 0, field_result),
        BitVecVal(0x80000000, 32),
        BitVecVal(0, 32)
    )

    return result


def Fr_addl1ns2_field_semantics(rsi, ecx):
    """Finite field semantics"""

    ecx_64 = SignExt(32, ecx)
    ecx_256 = ZeroExt(192, ecx_64)


    field_result = (rsi + ecx_256) % p256

    result = Concat(
        Extract(255, 192, field_result),
        Extract(191, 128, field_result),
        Extract(127, 64, field_result),
        Extract(63, 0, field_result),
        BitVecVal(0x80000000, 32),
        BitVecVal(0, 32)
    )

    return result


def comprehensive_Fr_addl1ns2_verification():
    """Verify equivalence UNSAT"""
    s = Solver()
    s.set("timeout", 30000)

    rsi = BitVec('rsi', 256)
    ecx = BitVec('ecx', 32)

    s.add(ULT(rsi, p256))

    assembly_result = Fr_addl1ns2_assembly_semantics(rsi, ecx)
    field_result = Fr_addl1ns2_field_semantics(rsi, ecx)

    s.add(Not(assembly_result == field_result))

    res = s.check()
    return res == unsat


if __name__ == '__main__':
    start_time = time.time()
    all_passed = comprehensive_Fr_addl1ns2_verification()
    end_time = time.time()

    print(f"\n=== Verifying Fr_addl1ns2 ===", flush=True)
    print(f"Fr_addl1ns2: {'✓ UNSAT' if all_passed else '✗ FAILED'}", flush=True)
    print(f'Total run time = {end_time - start_time}s')
