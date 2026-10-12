#!/usr/bin/env python3

"""
Verify correctness of rawSubSL assembly function
Based on assembly code at lines 2003-2039 of fr.asm
rawSubSL: Subtract long from short in finite field
Computes: (rsi - rdx) % p where rsi is short (64-bit) and rdx is long (256-bit)
"""
import time
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))
from asmCommands.ASMCommands import *


def rawSubSL_assembly_semantics(rsi_64, rdx_256):
    """
    Assembly semantics of rawSubSL
    Input:
        rsi_64: short format operand (64 bits)
        rdx_256: long format operand (256 bits)
    Output:
        result (256 bits): (rsi - rdx) % p

    Assembly logic:
    1. Subtract rdx[0] from rsi
    2. Subtract rdx[1/2/3] from 0 with borrow propagation
    3. If borrow occurred, add q to correct the result
    """

    d0 = Extract(63, 0, rdx_256)
    d1 = Extract(127, 64, rdx_256)
    d2 = Extract(191, 128, rdx_256)
    d3 = Extract(255, 192, rdx_256)


    result0, CF0, _, _, _ = SUB64(rsi_64, d0)


    result1, CF1, _, _, _ = SBB64(BitVecVal(0, 64), d1, CF0)


    result2, CF2, _, _, _ = SBB64(BitVecVal(0, 64), d2, CF1)


    result3, CF3, _, _, _ = SBB64(BitVecVal(0, 64), d3, CF2)


    result_temp = mk256(result0, result1, result2, result3)


    final_result = If(CF3,
                      (result_temp + p256) % (2**256),
                      result_temp)

    return final_result


def rawSubSL_field_semantics(rsi_64, rdx_256):
    """
    Finite field semantics of rawSubSL
    Mathematical specification: (rsi - rdx) % p
    """

    rsi_256 = ZeroExt(192, rsi_64)


    diff = rsi_256 - rdx_256


    need_add_p = ULT(rsi_256, rdx_256)

    result = If(need_add_p,
                diff + p256,
                diff)

    return result


def verify_rawSubSL_correctness():
    """
    Verify that assembly semantics matches field semantics
    """
    s = Solver()


    rsi_64 = BitVec('rsi_64', 64)
    rdx_256 = BitVec('rdx_256', 256)


    s.add(ULT(rdx_256, p256))


    assembly_result = rawSubSL_assembly_semantics(rsi_64, rdx_256)
    field_result = rawSubSL_field_semantics(rsi_64, rdx_256)


    s.add(Not(assembly_result == field_result))

    res = s.check()
    return res


def verify_rawSubSL_result_in_field():
    """
    Verify that result is always within finite field
    """
    s = Solver()

    rsi_64 = BitVec('rsi_64', 64)
    rdx_256 = BitVec('rdx_256', 256)

    s.add(ULT(rdx_256, p256))

    assembly_result = rawSubSL_assembly_semantics(rsi_64, rdx_256)


    s.add(Not(ULT(assembly_result, p256)))

    res = s.check()
    return res


def comprehensive_rawSubSL_verification():
    """
    Comprehensive verification of rawSubSL
    """
    results = []

    results.append(verify_rawSubSL_correctness() == unsat)
    results.append(verify_rawSubSL_result_in_field() == unsat)

    all_passed = all(results)
    return all_passed


if __name__ == '__main__':
    start_time = time.time()
    all_passed = comprehensive_rawSubSL_verification()
    end_time = time.time()

    print(f"\n=== Verifying rawSubSL ===", flush=True)
    print(f"rawSubSL: {'✓ UNSAT' if all_passed else '✗ FAILED'}", flush=True)
    print(f'Total run time = {end_time - start_time}s')

