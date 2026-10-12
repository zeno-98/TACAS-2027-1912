import time
from z3 import *
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))
from asmCommands.tools import *
from asmCommands.ASMCommands import p256, r256, r_inv_256


def Fr_mul_s1s2_no_overflow_assembly_semantics(rsi_320, rdx_320):
    """
    Bitwise semantics of assembly mul_s1s2 (no overflow case)
    Input: rsi_320 (320-bit short format), rdx_320 (320-bit short format)
    Output: 320-bit result (short format)
    """

    operand1_64 = Extract(63, 0, rsi_320)
    operand2_64 = Extract(63, 0, rdx_320)


    operand1_32 = Extract(31, 0, operand1_64)
    operand2_32 = Extract(31, 0, operand2_64)


    mul_result_64 = ZeroExt(32, operand1_32) * ZeroExt(32, operand2_32)


    result_320 = Concat(
        BitVecVal(0, 192),
        mul_result_64,
        BitVecVal(0x00000000, 32),
        BitVecVal(0, 32)
    )

    return result_320


def Fr_mul_s1s2_no_overflow_field_semantics(operand1, operand2):
    """
    Mathematical semantics of mul_s1s2 in finite field (no overflow case)
    """
    return (operand1 * operand2) % p256


def verify_Fr_mul_s1s2_no_overflow_consistency():
    """
    Verify consistency (no overflow case)
    """
    s = Solver()
    s.set("timeout", 30000)

    rsi_320 = BitVec('rsi_320', 320)
    rdx_320 = BitVec('rdx_320', 320)

    operand1_64 = Extract(63, 0, rsi_320)
    operand2_64 = Extract(63, 0, rdx_320)
    operand1_256 = ZeroExt(192, operand1_64)
    operand2_256 = ZeroExt(192, operand2_64)
    s.add(ULT(operand1_256, p256))
    s.add(ULT(operand2_256, p256))

    s.add(Extract(63, 32, rsi_320) == 0x00000000)
    s.add(Extract(63, 32, rdx_320) == 0x00000000)


    operand1_32 = Extract(31, 0, operand1_64)
    operand2_32 = Extract(31, 0, operand2_64)
    mul_result_64 = ZeroExt(32, operand1_32) * ZeroExt(32, operand2_32)
    s.add(Extract(63, 32, mul_result_64) == BitVecVal(0, 32))

    assembly_result = Fr_mul_s1s2_no_overflow_assembly_semantics(rsi_320, rdx_320)
    field_math_result = Fr_mul_s1s2_no_overflow_field_semantics(operand1_256, operand2_256)

    field_result_320 = Concat(
        BitVecVal(0, 192),
        Extract(63, 0, field_math_result),
        BitVecVal(0x00000000, 32),
        BitVecVal(0, 32)
    )

    s.add(Not(assembly_result == field_result_320))
    res = s.check()
    return res


def comprehensive_Fr_mul_s1s2_no_overflow_verification():
    """
    Comprehensive verification (no overflow case)
    """
    result = verify_Fr_mul_s1s2_no_overflow_consistency()
    return result == unsat


if __name__ == '__main__':
    start_time = time.time()
    all_passed = comprehensive_Fr_mul_s1s2_no_overflow_verification()
    end_time = time.time()

    print(f"\n=== Verifying Fr_mul_s1s2_no_overflow ===", flush=True)
    print(f"Fr_mul_s1s2_no_overflow: {'✓ UNSAT' if all_passed else '✗ FAILED'}", flush=True)
    print(f'Total run time = {end_time - start_time}s')
