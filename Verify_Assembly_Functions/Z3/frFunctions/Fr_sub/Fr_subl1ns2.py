import time
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))
from asmCommands.tools import *
from asmCommands.ASMCommands import p256


def Fr_subl1ns2_assembly_semantics(rsi, ecx):
    """
    Bitwise semantics of assembly Fr_subl1ns2
    Input: rsi (256-bit long format), ecx (32-bit short integer)
    Output: 320-bit result (40 bytes)
    """

    rdx = SignExt(32, ecx)


    is_negative = rdx < 0


    rdx_256 = SignExt(192, rdx)


    result_value = If(is_negative,
                     rsi + (-rdx_256),
                     rsi - rdx_256)


    field_diff = If(is_negative,
                   If(ULT(result_value, p256), result_value, result_value - p256),
                   If(ULT(rsi, rdx_256), result_value + p256, result_value))


    result = Concat(
        Extract(255, 192, field_diff),
        Extract(191, 128, field_diff),
        Extract(127, 64, field_diff),
        Extract(63, 0, field_diff),
        BitVecVal(0x80000000, 32),
        BitVecVal(0, 32)
    )

    return result


def Fr_subl1ns2_field_semantics(rsi, ecx):
    """
    Mathematical semantics of Fr_subl1ns2 in finite field
    Directly use finite field operation: (rsi - ecx) mod p
    """

    ecx_256 = SignExt(224, ecx)


    field_result = (rsi - ecx_256) % p256


    result = Concat(
        Extract(255, 192, field_result),
        Extract(191, 128, field_result),
        Extract(127, 64, field_result),
        Extract(63, 0, field_result),
        BitVecVal(0x80000000, 32),
        BitVecVal(0, 32)
    )

    return result


def verify_Fr_subl1ns2_consistency():
    """
    Verify consistency between Fr_subl1ns2 assembly semantics and finite field semantics
    """
    s = Solver()


    rsi = BitVec('rsi', 256)
    ecx = BitVec('ecx', 32)


    s.add(ULT(rsi, p256))


    assembly_result = Fr_subl1ns2_assembly_semantics(rsi, ecx)


    field_result = Fr_subl1ns2_field_semantics(rsi, ecx)


    asm_calc = Extract(319, 64, assembly_result)
    field_calc = Extract(319, 64, field_result)


    consistency = asm_calc == field_calc
    s.add(Not(consistency))

    res = s.check()
    return res


def comprehensive_Fr_subl1ns2_verification():
    """
    Comprehensive verification of Fr_subl1ns2
    """
    result = verify_Fr_subl1ns2_consistency()
    return result == unsat


if __name__ == '__main__':
    start_time = time.time()
    all_passed = comprehensive_Fr_subl1ns2_verification()
    end_time = time.time()

    print(f"\n=== Verifying Fr_subl1ns2 ===", flush=True)
    print(f"Fr_subl1ns2: {'✓ UNSAT' if all_passed else '✗ FAILED'}", flush=True)
    print(f'Total run time = {end_time - start_time}s')
