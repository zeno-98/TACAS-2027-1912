#!/usr/bin/env python3

"""
Verify correctness of rawAddLS assembly function
Based on assembly code at lines 1523-1581 of fr.asm
rawAddLS: Add long format (256-bit) with short format (64-bit)
"""
import time
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))
from asmCommands.ASMCommands import *


def rawAddLS_assembly_semantics(rsi_256, rdx_64):
    """
    Assembly semantics of rawAddLS
    Input:
        rsi_256: long format operand (256 bits, 4 x 64-bit limbs)
        rdx_64: short format operand (64 bits)
    Output:
        result (256 bits): (rsi + rdx) % p

    Assembly logic:
    1. add rdx, [rsi] - Add short value to first limb
    2. adc with carry propagation through remaining limbs
    3. If carry or result >= p, subtract p
    """

    s0 = Extract(63, 0, rsi_256)
    s1 = Extract(127, 64, rsi_256)
    s2 = Extract(191, 128, rsi_256)
    s3 = Extract(255, 192, rsi_256)


    sum0, CF0, _, _, _ = ADD64(rdx_64, s0)


    sum1, CF1, _, _, _ = ADC64(BitVecVal(0, 64), s1, CF0)


    sum2, CF2, _, _, _ = ADC64(BitVecVal(0, 64), s2, CF1)


    sum3, CF3, _, _, _ = ADC64(BitVecVal(0, 64), s3, CF2)


    result = mk256(sum0, sum1, sum2, sum3)


    need_reduction = Or(CF3, UGE(result, p256))

    final_result = If(need_reduction, result - p256, result)

    return final_result


def rawAddLS_field_semantics(rsi_256, rdx_64):
    """
    Finite field semantics of rawAddLS
    Mathematical specification: (rsi + rdx) % p
    """

    rdx_256 = ZeroExt(192, rdx_64)


    result = (rsi_256 + rdx_256) % p256

    return result


def verify_rawAddLS_correctness():
    """
    Verify that assembly semantics matches field semantics
    """
    s = Solver()


    rsi_256 = BitVec('rsi_256', 256)
    rdx_64 = BitVec('rdx_64', 64)


    s.add(ULT(rsi_256, p256))


    assembly_result = rawAddLS_assembly_semantics(rsi_256, rdx_64)
    field_result = rawAddLS_field_semantics(rsi_256, rdx_64)


    s.add(Not(assembly_result == field_result))

    res = s.check()
    return res


def verify_rawAddLS_result_in_field():
    """
    Verify that result is always within finite field
    """
    s = Solver()

    rsi_256 = BitVec('rsi_256', 256)
    rdx_64 = BitVec('rdx_64', 64)

    s.add(ULT(rsi_256, p256))

    assembly_result = rawAddLS_assembly_semantics(rsi_256, rdx_64)


    s.add(Not(ULT(assembly_result, p256)))

    res = s.check()
    return res


def comprehensive_rawAddLS_verification():
    """
    Comprehensive verification of rawAddLS
    """
    results = []

    results.append(verify_rawAddLS_correctness() == unsat)
    results.append(verify_rawAddLS_result_in_field() == unsat)

    all_passed = all(results)
    return all_passed


if __name__ == '__main__':
    start_time = time.time()
    all_passed = comprehensive_rawAddLS_verification()
    end_time = time.time()

    print(f"\n=== Verifying rawAddLS ===", flush=True)
    print(f"rawAddLS: {'✓ UNSAT' if all_passed else '✗ FAILED'}", flush=True)
    print(f'Total run time = {end_time - start_time}s')

