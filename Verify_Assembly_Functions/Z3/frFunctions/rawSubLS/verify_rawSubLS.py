#!/usr/bin/env python3

"""
Verify correctness of rawSubLS assembly function
Based on assembly code at lines 1949-1987 of fr.asm
rawSubLS: Subtract short from long in finite field
Computes: (rsi - rdx) % p
"""
import time
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))
from asmCommands.ASMCommands import *


def rawSubLS_assembly_semantics(rsi_256, rdx_64):
    """
    Assembly semantics of rawSubLS
    Input:
        rsi_256: long format operand (256 bits)
        rdx_64: short format operand (64 bits)
    Output:
        result (256 bits): (rsi - rdx) % p

    Assembly logic:
    1. Subtract rdx from first limb of rsi
    2. Propagate borrow through remaining limbs
    3. If borrow occurred (jnc), add q to correct the result
    """

    s0 = Extract(63, 0, rsi_256)
    s1 = Extract(127, 64, rsi_256)
    s2 = Extract(191, 128, rsi_256)
    s3 = Extract(255, 192, rsi_256)


    result0, CF0, _, _, _ = SUB64(s0, rdx_64)


    result1, CF1, _, _, _ = SBB64(s1, BitVecVal(0, 64), CF0)


    result2, CF2, _, _, _ = SBB64(s2, BitVecVal(0, 64), CF1)


    result3, CF3, _, _, _ = SBB64(s3, BitVecVal(0, 64), CF2)


    result_temp = mk256(result0, result1, result2, result3)


    final_result = If(CF3,
                      (result_temp + p256) % (2**256),
                      result_temp)

    return final_result


def rawSubLS_field_semantics(rsi_256, rdx_64):
    """
    Finite field semantics of rawSubLS
    Mathematical specification: (rsi - rdx) % p
    """

    rdx_256 = ZeroExt(192, rdx_64)


    diff = rsi_256 - rdx_256


    need_add_p = ULT(rsi_256, rdx_256)

    result = If(need_add_p,
                diff + p256,
                diff)

    return result


def verify_rawSubLS_correctness():
    """
    Verify that assembly semantics matches field semantics
    """
    s = Solver()


    rsi_256 = BitVec('rsi_256', 256)
    rdx_64 = BitVec('rdx_64', 64)


    s.add(ULT(rsi_256, p256))


    assembly_result = rawSubLS_assembly_semantics(rsi_256, rdx_64)
    field_result = rawSubLS_field_semantics(rsi_256, rdx_64)


    s.add(Not(assembly_result == field_result))

    res = s.check()
    return res


def verify_rawSubLS_result_in_field():
    """
    Verify that result is always within finite field
    """
    s = Solver()

    rsi_256 = BitVec('rsi_256', 256)
    rdx_64 = BitVec('rdx_64', 64)

    s.add(ULT(rsi_256, p256))

    assembly_result = rawSubLS_assembly_semantics(rsi_256, rdx_64)


    s.add(Not(ULT(assembly_result, p256)))

    res = s.check()
    return res


def comprehensive_rawSubLS_verification():
    """
    Comprehensive verification of rawSubLS
    """
    results = []

    results.append(verify_rawSubLS_correctness() == unsat)
    results.append(verify_rawSubLS_result_in_field() == unsat)

    all_passed = all(results)
    return all_passed


if __name__ == '__main__':
    start_time = time.time()
    all_passed = comprehensive_rawSubLS_verification()
    end_time = time.time()

    print(f"\n=== Verifying rawSubLS ===", flush=True)
    print(f"rawSubLS: {'✓ UNSAT' if all_passed else '✗ FAILED'}", flush=True)
    print(f'Total run time = {end_time - start_time}s')

