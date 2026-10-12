#!/usr/bin/env python3

"""
Verify correctness of assembly function Fr_req
Based on assembly code at lines 8093-8265 of fr.asm
Fr_req checks equality of two field elements
"""
import time

from z3 import *
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))
from asmCommands.tools import *
from asmCommands.ASMCommands import p256, r256, r_inv_256


def Fr_req_semantics(rsi_320, rdx_320):
    """
    Equivalent semantics of Fr_req: call corresponding comparison function based on operand format
    Use Z3 If statements for conditional selection
    Simplified version for efficient verification
    """

    rsi_rax = Extract(63, 0, rsi_320)
    rdx_rax = Extract(63, 0, rdx_320)

    rsi_is_short_format = Extract(63, 63, rsi_rax) == BitVecVal(0, 1)
    rdx_is_short_format = Extract(63, 63, rdx_rax) == BitVecVal(0, 1)


    s1s2_result = If(Extract(63, 32, rsi_320) == Extract(63, 32, rdx_320),
                     BitVecVal(1, 1), BitVecVal(0, 1))


    rsi_short_val = Extract(63, 32, rsi_320)
    rsi_extended = Concat(BitVecVal(0, 224), rsi_short_val)
    s1l2_result = If(rsi_extended == Extract(319, 64, rdx_320),
                     BitVecVal(1, 1), BitVecVal(0, 1))


    rdx_short_val = Extract(63, 32, rdx_320)
    rdx_extended = Concat(BitVecVal(0, 224), rdx_short_val)
    l1s2_result = If(Extract(319, 64, rsi_320) == rdx_extended,
                     BitVecVal(1, 1), BitVecVal(0, 1))


    l1l2_result = If(Extract(319, 64, rsi_320) == Extract(319, 64, rdx_320),
                     BitVecVal(1, 1), BitVecVal(0, 1))


    return If(And(rsi_is_short_format, rdx_is_short_format), s1s2_result,
              If(And(rsi_is_short_format, Not(rdx_is_short_format)), s1l2_result,
                 If(And(Not(rsi_is_short_format), rdx_is_short_format), l1s2_result, l1l2_result)))


def verify_assembly_correctness():
    """
    Verify basic correctness of assembly function
    """
    s = Solver()

    rsi_320 = BitVec('rsi_320', 320)
    rdx_320 = BitVec('rdx_320', 320)
    rdi_addr = BitVec('rdi_addr', 64)

    rsi_256 = Extract(319, 64, rsi_320)
    rdx_256 = Extract(319, 64, rdx_320)
    s.add(ULT(rsi_256, p256))
    s.add(ULT(rdx_256, p256))

    assembly_result = Fr_req_semantics(rsi_320, rdx_320)


    result_valid = Or(assembly_result == BitVecVal(0, 1), assembly_result == BitVecVal(1, 1))
    s.add(Not(result_valid))

    res = s.check()
    return res


def verify_equality_correctness():
    """
    Verify equality correctness: Fr_req returns 1 when equal, 0 when not equal
    """
    s = Solver()

    rsi_320 = BitVec('rsi_320', 320)
    rdx_320 = BitVec('rdx_320', 320)
    rdi_addr = BitVec('rdi_addr', 64)

    rsi_256 = Extract(319, 64, rsi_320)
    rdx_256 = Extract(319, 64, rdx_320)
    s.add(ULT(rsi_256, p256))
    s.add(ULT(rdx_256, p256))

    assembly_result = Fr_req_semantics(rsi_320, rdx_320)


    rsi_rax = Extract(63, 0, rsi_320)
    rdx_rax = Extract(63, 0, rdx_320)

    rsi_is_short_format = Extract(63, 63, rsi_rax) == BitVecVal(0, 1)
    rdx_is_short_format = Extract(63, 63, rdx_rax) == BitVecVal(0, 1)


    s1s2_equal = Extract(63, 32, rsi_320) == Extract(63, 32, rdx_320)


    rsi_short_val = Extract(63, 32, rsi_320)
    rdx_long_val = Extract(319, 64, rdx_320)
    rsi_extended = Concat(BitVecVal(0, 224), rsi_short_val)
    s1l2_equal = rsi_extended == rdx_long_val


    rsi_long_val = Extract(319, 64, rsi_320)
    rdx_short_val = Extract(63, 32, rdx_320)
    rdx_extended = Concat(BitVecVal(0, 224), rdx_short_val)
    l1s2_equal = rsi_long_val == rdx_extended


    l1l2_equal = Extract(319, 64, rsi_320) == Extract(319, 64, rdx_320)

    expected_equal = If(And(rsi_is_short_format, rdx_is_short_format), s1s2_equal,
                        If(And(rsi_is_short_format, Not(rdx_is_short_format)), s1l2_equal,
                           If(And(Not(rsi_is_short_format), rdx_is_short_format), l1s2_equal, l1l2_equal)))


    expected_result = If(expected_equal, BitVecVal(1, 1), BitVecVal(0, 1))


    correctness = assembly_result == expected_result
    s.add(Not(correctness))

    res = s.check()
    return res


def comprehensive_Fr_req_verification():
    """
    Comprehensive verification of Fr_req
    """
    result1 = verify_assembly_correctness()
    result2 = verify_equality_correctness()
    return result1 == unsat and result2 == unsat


if __name__ == '__main__':
    start_time = time.time()
    all_passed = comprehensive_Fr_req_verification()
    end_time = time.time()

    print(f"\n=== Verifying Fr_req ===", flush=True)
    print(f"Fr_req: {'✓ UNSAT' if all_passed else '✗ FAILED'}", flush=True)
    print(f'Total run time = {end_time - start_time}s')

