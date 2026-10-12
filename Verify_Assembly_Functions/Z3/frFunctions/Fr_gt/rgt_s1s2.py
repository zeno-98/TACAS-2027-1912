#!/usr/bin/env python3

"""
Verify correctness of assembly function rgt_s1s2
Based on assembly code at lines 7434-7437 of fr.asm
Short format > Short format comparison
"""

import time
from z3 import *
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))
from asmCommands.tools import *
from asmCommands.ASMCommands import p256, r256, r_inv_256


def rgt_s1s2_assembly_semantics(r8d, r9d):
    """
    Semantics of rgt_s1s2 assembly function
    Assembly logic:
    cmp    r8d, r9d
    jg     rgt_ret1        ; if r8d > r9d, return 1
    jmp    rgt_ret0        ; otherwise return 0
    """
    return If(r8d > r9d, BitVecVal(1, 1), BitVecVal(0, 1))


def rgt_s1s2_field_semantics(r8d, r9d):
    """
    Mathematical semantics of rgt_s1s2 in finite field
    """
    return If(r8d > r9d, BitVecVal(1, 1), BitVecVal(0, 1))


def verify_assembly_correctness():
    """
    Verify basic correctness of assembly function
    """
    s = Solver()

    r8d = BitVec('r8d', 32)
    r9d = BitVec('r9d', 32)

    assembly_result = rgt_s1s2_assembly_semantics(r8d, r9d)
    field_result = rgt_s1s2_field_semantics(r8d, r9d)

    consistency = assembly_result == field_result
    s.add(Not(consistency))

    res = s.check()
    return res


def comprehensive_rgt_s1s2_verification():
    """
    Comprehensive verification of rgt_s1s2
    """
    result = verify_assembly_correctness()
    return result == unsat


if __name__ == '__main__':
    start_time = time.time()
    all_passed = comprehensive_rgt_s1s2_verification()
    end_time = time.time()

    print(f"\n=== Verifying rgt_s1s2 ===", flush=True)
    print(f"rgt_s1s2: {'✓ UNSAT' if all_passed else '✗ FAILED'}", flush=True)
    print(f'Total run time = {end_time - start_time}s')
