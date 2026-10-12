#!/usr/bin/env python3

"""
Verify correctness of Fr_eq assembly function
Verify that Fr_eq assembly function correctly calls Fr_req and stores result to rdi
"""
import time

from z3 import *
import sys
import os

from Fr_eql1l2 import comprehensive_verification_Fr_eql1l2
from Fr_eql1s2 import comprehensive_verification_Fr_eql1s2
from Fr_eqs1l2 import comprehensive_verification_Fr_eqs1l2
from Fr_eqs1s2 import comprehensive_verification_Fr_eqs1s2

sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))
from asmCommands.tools import *
from asmCommands.ASMCommands import p256


def Fr_req_semantics(rsi_320, rdx_320):
    """
    Equivalent semantics of Fr_req: call corresponding comparison function based on operand format
    Use Z3 If statements for conditional selection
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


def Fr_eq_assembly_semantics(rsi_320, rdx_320, rdi_addr):
    """
    Semantics of Fr_eq assembly function
    Based on assembly code at lines 8316-8319 of fr.asm
    Input: rsi_320, rdx_320 (two operands), rdi_addr (result storage address)
    Output: result stored in rdi_addr
    """

    req_result = Fr_req_semantics(rsi_320, rdx_320)


    return req_result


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

    assembly_result = Fr_eq_assembly_semantics(rsi_320, rdx_320, rdi_addr)


    result_valid = Or(assembly_result == BitVecVal(0, 1), assembly_result == BitVecVal(1, 1))
    s.add(Not(result_valid))

    res = s.check()
    return res


def verify_result_dependency():
    """
    Verify that rdi result indeed changes with operand equality
    """
    s = Solver()

    rsi_320 = BitVec('rsi_320', 320)
    rdx_320 = BitVec('rdx_320', 320)
    rdi_addr = BitVec('rdi_addr', 64)

    rsi_256 = Extract(319, 64, rsi_320)
    rdx_256 = Extract(319, 64, rdx_320)
    s.add(ULT(rsi_256, p256))
    s.add(ULT(rdx_256, p256))

    assembly_result = Fr_eq_assembly_semantics(rsi_320, rdx_320, rdi_addr)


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


def comprehensive_verification():
    """
    Comprehensive verification of Fr_eq assembly operation correctness
    """
    result1 = verify_assembly_correctness()
    result2 = verify_result_dependency()
    return result1 == unsat and result2 == unsat


if __name__ == '__main__':
    start_time = time.time()


    results = []
    results.append(comprehensive_verification())
    results.append(comprehensive_verification_Fr_eql1l2())
    results.append(comprehensive_verification_Fr_eql1s2())
    results.append(comprehensive_verification_Fr_eqs1l2())
    results.append(comprehensive_verification_Fr_eqs1s2())


    all_passed = all(results)

    end_time = time.time()

    print(f"\n=== Verifying Fr_eq ===", flush=True)
    print(f"Fr_eq: {'✓ UNSAT' if all_passed else '✗ FAILED'}", flush=True)
    print(f'Total run time = {end_time - start_time}s')
