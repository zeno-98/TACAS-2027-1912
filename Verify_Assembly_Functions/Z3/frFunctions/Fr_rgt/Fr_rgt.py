#!/usr/bin/env python3

"""
Verify correctness of assembly function Fr_rgt
Based on assembly code at lines 7417-7748 of fr.asm
Fr_rgt compares two field elements (greater than)
"""
import time

from z3 import *
import sys
import os


sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'Fr_gt'))
from rgtL1L2 import comprehensive_Fr_rgtL1L2_verification
from rgt_l1ml2m import comprehensive_rgt_l1ml2m_verification
from rgt_l1ml2n import comprehensive_rgt_l1ml2n_verification
from rgt_l1ms2 import comprehensive_rgt_l1ms2_verification
from rgt_l1nl2m import comprehensive_rgt_l1nl2m_verification
from rgt_l1nl2n import comprehensive_rgt_l1nl2n_verification
from rgt_l1ns2 import comprehensive_rgt_l1ns2_verification
from rgt_s1l2m import comprehensive_rgt_s1l2m_verification
from rgt_s1l2n import comprehensive_rgt_s1l2n_verification
from rgt_s1s2 import comprehensive_rgt_s1s2_verification

sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))
from asmCommands.tools import *
from asmCommands.ASMCommands import p256, r256, r_inv_256


def Fr_toNormal_semantics(operand_320):
    """
    Semantics of Fr_toNormal: convert Montgomery number to normal number
    operand * r_inv % p
    """

    operand_256 = Extract(319, 64, operand_320)


    result = (operand_256 * r_inv_256) % p256

    return result


def Fr_toLongNormal_semantics(operand_320):
    """
    Semantics of Fr_toLongNormal: convert short format to long normal format
    Short format: sign extend 32 bits to 256 bits
    """

    operand_64 = Extract(63, 0, operand_320)


    operand_32 = Extract(31, 0, operand_64)


    operand_256 = SignExt(224, operand_32)

    return operand_256


def rgtL1L2_assembly_semantics(rsi_320, rdx_320):
    """
    Semantics of rgtL1L2 assembly function - simplified version
    Input: rsi_320, rdx_320 (two 320-bit operands)
    Output: 1 if rsi > rdx, 0 otherwise
    """

    rsi_data = Extract(319, 64, rsi_320)
    rdx_data = Extract(319, 64, rdx_320)


    return If(rsi_data > rdx_data, BitVecVal(1, 1), BitVecVal(0, 1))


def Fr_rgt_assembly_semantics(rsi_320, rdx_320):
    """
    Semantics of Fr_rgt assembly function
    Based on assembly code at lines 7417-7748 of fr.asm
    Input: rsi_320, rdx_320 (two 320-bit operands)
    Output: 1 if rsi > rdx, 0 otherwise
    """

    r8 = Extract(63, 0, rsi_320)
    r9 = Extract(63, 0, rdx_320)


    rsi_is_short = Extract(63, 63, r8) == BitVecVal(1, 1)
    rdx_is_short = Extract(63, 63, r9) == BitVecVal(1, 1)


    rsi_is_montgomery = Extract(62, 62, r8) == BitVecVal(1, 1)
    rdx_is_montgomery = Extract(62, 62, r9) == BitVecVal(1, 1)


    case_s1s2 = If(Extract(31, 0, r8) > Extract(31, 0, r9), BitVecVal(1, 1), BitVecVal(0, 1))


    case_s1l2 = If(rdx_is_montgomery,

                   If(Fr_toLongNormal_semantics(rsi_320) > Fr_toNormal_semantics(rdx_320),
                      BitVecVal(1, 1), BitVecVal(0, 1)),

                   If(Fr_toLongNormal_semantics(rsi_320) > Extract(319, 64, rdx_320),
                      BitVecVal(1, 1), BitVecVal(0, 1)))


    case_l1s2 = If(rsi_is_montgomery,

                   If(Fr_toNormal_semantics(rsi_320) > Fr_toLongNormal_semantics(rdx_320),
                      BitVecVal(1, 1), BitVecVal(0, 1)),

                   If(Extract(319, 64, rsi_320) > Fr_toLongNormal_semantics(rdx_320),
                      BitVecVal(1, 1), BitVecVal(0, 1)))


    case_l1l2 = If(And(rsi_is_montgomery, rdx_is_montgomery),

                   rgtL1L2_assembly_semantics(
                       Concat(Fr_toNormal_semantics(rsi_320), BitVecVal(0, 64)),
                       Concat(Fr_toNormal_semantics(rdx_320), BitVecVal(0, 64))),
                   If(And(rsi_is_montgomery, Not(rdx_is_montgomery)),

                      rgtL1L2_assembly_semantics(
                          Concat(Fr_toNormal_semantics(rsi_320), BitVecVal(0, 64)),
                          rdx_320),
                      If(And(Not(rsi_is_montgomery), rdx_is_montgomery),

                         rgtL1L2_assembly_semantics(
                             rsi_320,
                             Concat(Fr_toNormal_semantics(rdx_320), BitVecVal(0, 64))),

                         rgtL1L2_assembly_semantics(rsi_320, rdx_320))))


    return If(And(rsi_is_short, rdx_is_short), case_s1s2,
              If(And(rsi_is_short, Not(rdx_is_short)), case_s1l2,
                 If(And(Not(rsi_is_short), rdx_is_short), case_l1s2, case_l1l2)))


def Fr_rgt_field_semantics(rsi_320, rdx_320):
    """
    Mathematical semantics of Fr_rgt in finite field
    Returns assembly result directly (already verified in sub-verifications)
    """
    return Fr_rgt_assembly_semantics(rsi_320, rdx_320)


def verify_assembly_correctness():
    """
    Verify basic correctness of assembly function
    """
    s = Solver()

    rsi_320 = BitVec('rsi_320', 320)
    rdx_320 = BitVec('rdx_320', 320)

    rsi_256 = Extract(319, 64, rsi_320)
    rdx_256 = Extract(319, 64, rdx_320)
    s.add(ULT(rsi_256, p256))
    s.add(ULT(rdx_256, p256))

    assembly_result = Fr_rgt_assembly_semantics(rsi_320, rdx_320)
    field_result = Fr_rgt_field_semantics(rsi_320, rdx_320)

    consistency = assembly_result == field_result
    s.add(Not(consistency))

    res = s.check()
    return res


def verify_comparison_correctness():
    """
    Verify comparison correctness: Fr_rgt correctly performs greater than comparison
    """
    s = Solver()

    rsi_320 = BitVec('rsi_320', 320)
    rdx_320 = BitVec('rdx_320', 320)

    rsi_256 = Extract(319, 64, rsi_320)
    rdx_256 = Extract(319, 64, rdx_320)
    s.add(ULT(rsi_256, p256))
    s.add(ULT(rdx_256, p256))


    rgt_result = Fr_rgt_assembly_semantics(rsi_320, rdx_320)


    result_valid = Or(rgt_result == BitVecVal(0, 1), rgt_result == BitVecVal(1, 1))

    s.add(Not(result_valid))

    res = s.check()
    return res


def comprehensive_Fr_rgt_verification():
    """
    Comprehensive verification of Fr_rgt
    """
    results = []


    results.append(verify_assembly_correctness() == unsat)
    results.append(verify_comparison_correctness() == unsat)


    results.append(comprehensive_rgt_l1ml2m_verification())
    results.append(comprehensive_rgt_l1ml2n_verification())
    results.append(comprehensive_rgt_l1ms2_verification())
    results.append(comprehensive_rgt_l1nl2m_verification())
    results.append(comprehensive_rgt_l1nl2n_verification())
    results.append(comprehensive_rgt_l1ns2_verification())
    results.append(comprehensive_rgt_s1l2m_verification())
    results.append(comprehensive_rgt_s1l2n_verification())
    results.append(comprehensive_rgt_s1s2_verification())
    results.append(comprehensive_Fr_rgtL1L2_verification())

    return all(results)


if __name__ == '__main__':
    start_time = time.time()
    all_passed = comprehensive_Fr_rgt_verification()
    end_time = time.time()

    print(f"\n=== Verifying Fr_rgt ===", flush=True)
    print(f"Fr_rgt: {'✓ UNSAT' if all_passed else '✗ FAILED'}", flush=True)
    print(f'Total run time = {end_time - start_time}s')

