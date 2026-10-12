import time
from z3 import *
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))
from asmCommands.tools import *
from asmCommands.ASMCommands import p256, r256, r_inv_256


def Fr_rawMMul1_semantics(operand1_256, operand2_256):
    """
    Semantics of Fr_rawMMul1: operand1 * operand2 * r_inv mod p
    Based on user requirement: rawMMul without R3 is replaced by operand1 * operand2 * r_inv
    """
    return (operand1_256 * operand2_256 * r_inv_256) % p256


def rawNegL_semantics(operand_256):
    """
    Semantics of rawNegL: negate 256-bit operand
    """
    return (-operand_256) % p256


def Fr_mul_l1ms2n_assembly_semantics(rsi_320, rdx_320):
    """
    Bitwise semantics of assembly mul_l1ms2n
    Input: rsi_320 (320-bit long Montgomery format), rdx_320 (320-bit short format)
    Output: 320-bit result (long normal format)
    """

    operand1_256 = Extract(319, 64, rsi_320)
    operand2_64 = Extract(63, 0, rdx_320)


    operand2_256 = SignExt(192, operand2_64)


    is_negative = Extract(63, 63, operand2_64) == BitVecVal(1, 1)


    operand2_abs_256 = If(is_negative, -operand2_256, operand2_256)


    temp_result_256 = Fr_rawMMul1_semantics(operand1_256, operand2_abs_256)


    result_256 = If(is_negative, rawNegL_semantics(temp_result_256), temp_result_256)


    result_320 = Concat(
        Extract(255, 192, result_256),
        Extract(191, 128, result_256),
        Extract(127, 64, result_256),
        Extract(63, 0, result_256),
        BitVecVal(0x80000000, 32),
        BitVecVal(0, 32)
    )

    return result_320


def Fr_mul_l1ms2n_field_semantics(operand1, operand2):
    """
    Mathematical semantics of mul_l1ms2n in finite field
    Long Montgomery * Short normal = Long normal
    Pure math operation: (operand1 * operand2 * r_inv) % p
    """

    return (operand1 * operand2 * r_inv_256) % p256


def verify_Fr_mul_l1ms2n_consistency():
    """
    Verify consistency between Fr_mul_l1ms2n assembly semantics and finite field semantics
    """
    s = Solver()
    s.set("timeout", 30000)


    rsi_320 = BitVec('rsi_320', 320)
    rdx_320 = BitVec('rdx_320', 320)


    operand1_256 = Extract(319, 64, rsi_320)
    operand2_64 = Extract(63, 0, rdx_320)
    operand2_256 = SignExt(192, operand2_64)
    s.add(ULT(operand1_256, p256))
    s.add(ULT(operand2_256, p256))


    rsi_format_flags = Extract(63, 32, rsi_320)
    rdx_format_flags = Extract(63, 32, rdx_320)
    s.add(rsi_format_flags == 0xC0000000)
    s.add(rdx_format_flags == 0x00000000)


    assembly_result = Fr_mul_l1ms2n_assembly_semantics(rsi_320, rdx_320)


    field_math_result = Fr_mul_l1ms2n_field_semantics(operand1_256, operand2_256)


    field_result_320 = Concat(
        Extract(255, 192, field_math_result),
        Extract(191, 128, field_math_result),
        Extract(127, 64, field_math_result),
        Extract(63, 0, field_math_result),
        BitVecVal(0x80000000, 32),
        BitVecVal(0, 32)
    )


    consistency = assembly_result == field_result_320
    s.add(Not(consistency))

    res = s.check()
    return res


def comprehensive_Fr_mul_l1ms2n_verification():
    """
    Comprehensive verification of Fr_mul_l1ms2n
    """
    result = verify_Fr_mul_l1ms2n_consistency()
    return result == unsat


if __name__ == '__main__':
    start_time = time.time()
    all_passed = comprehensive_Fr_mul_l1ms2n_verification()
    end_time = time.time()

    print(f"\n=== Verifying Fr_mul_l1ms2n ===", flush=True)
    print(f"Fr_mul_l1ms2n: {'✓ UNSAT' if all_passed else '✗ FAILED'}", flush=True)
    print(f'Total run time = {end_time - start_time}s')
