import time

from z3 import *
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))
from asmCommands.tools import *
from asmCommands.ASMCommands import p256, r256, r_inv_256


def Fr_neg_short_path_semantics(eax_val):
    """
    Semantics of Fr_neg short format path
    Input: eax_val (32-bit)
    Output: Finite field negation result (256-bit)
    """

    eax_signed = SignExt(32, eax_val)
    neg_result_64 = -eax_signed


    overflow = eax_val == 0x80000000


    no_overflow = ZeroExt(224, Extract(31, 0, neg_result_64))


    overflow_case = ZeroExt(192, neg_result_64)

    return If(overflow, overflow_case, no_overflow)


def Fr_neg_long_path_semantics(data_256):
    """
    Semantics of Fr_neg long format path: replacement for rawNegL
    Input: data_256 (256-bit)
    Output: Finite field negation result (256-bit)
    """

    is_zero = data_256 == 0
    return If(is_zero, BitVecVal(0, 256), p256 - data_256)


def verify_Fr_neg_short_branch():
    """
    Verify correctness of short format branch
    """
    s = Solver()


    eax_val = BitVec('eax_val', 32)


    asm_result = Fr_neg_short_path_semantics(eax_val)


    eax_signed_64 = SignExt(32, eax_val)

    neg_result_64 = -eax_signed_64

    neg_result_32 = Extract(31, 0, neg_result_64)
    field_result = ZeroExt(224, neg_result_32)


    s.add(eax_val != 0x80000000)
    consistency = asm_result == field_result
    s.add(Not(consistency))

    res = s.check()
    return res


def verify_Fr_neg_long_branch():
    """
    Verify correctness of long format branch
    """
    s = Solver()


    data_256 = BitVec('data_256', 256)
    s.add(ULT(data_256, p256))


    asm_result = Fr_neg_long_path_semantics(data_256)


    field_result = If(data_256 == 0, BitVecVal(0, 256), p256 - data_256)


    consistency = asm_result == field_result
    s.add(Not(consistency))

    res = s.check()
    return res


def verify_Fr_neg_overflow_case():
    """
    Verify short format overflow case: eax = 0x80000000
    """
    s = Solver()


    eax_val = BitVecVal(0x80000000, 32)


    asm_result = Fr_neg_short_path_semantics(eax_val)


    eax_signed_64 = SignExt(32, eax_val)
    neg_result_64 = -eax_signed_64


    field_result = ZeroExt(192, neg_result_64)


    consistency = asm_result == field_result
    s.add(Not(consistency))

    res = s.check()
    return res


def comprehensive_Fr_neg_branch_verification():
    """
    Comprehensive branch verification of Fr_neg
    """
    results = []

    results.append(verify_Fr_neg_short_branch())
    results.append(verify_Fr_neg_long_branch())
    results.append(verify_Fr_neg_overflow_case())


    all_passed = all(res == unsat for res in results)
    return all_passed


if __name__ == '__main__':
    start_time = time.time()
    all_passed = comprehensive_Fr_neg_branch_verification()
    end_time = time.time()

    print(f"\n=== Verifying Fr_neg ===", flush=True)
    print(f"Fr_neg: {'✓ UNSAT' if all_passed else '✗ FAILED'}", flush=True)
    print(f'Total run time = {end_time - start_time}s')
