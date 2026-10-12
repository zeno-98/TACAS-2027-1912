import time
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))
from asmCommands.tools import *
from asmCommands.ASMCommands import p256


def Fr_subl1ms2m_assembly_semantics(rsi, rdx):
    """
    Bitwise semantics of assembly Fr_subl1ms2m
    Input: rsi (256-bit long format), rdx (256-bit operand)
    Output: 320-bit result (40 bytes)
    """


    raw_diff = rsi - rdx
    lt = ULT(rsi, rdx)
    rawSubLL_result = If(lt, raw_diff + p256, raw_diff)


    result = Concat(
        Extract(255, 192, rawSubLL_result),
        Extract(191, 128, rawSubLL_result),
        Extract(127, 64, rawSubLL_result),
        Extract(63, 0, rawSubLL_result),
        BitVecVal(0xC0000000, 32),
        BitVecVal(0, 32)
    )

    return result


def Fr_subl1ms2m_field_semantics(rsi, rdx):
    """
    Mathematical semantics of Fr_subl1ms2m in finite field
    Directly use finite field operation: (rsi - rdx) mod p
    """

    field_result = (rsi - rdx) % p256


    result = Concat(
        Extract(255, 192, field_result),
        Extract(191, 128, field_result),
        Extract(127, 64, field_result),
        Extract(63, 0, field_result),
        BitVecVal(0xC0000000, 32),
        BitVecVal(0, 32)
    )

    return result


def verify_Fr_subl1ms2m_consistency():
    """
    Verify consistency between Fr_subl1ms2m assembly semantics and finite field semantics
    """
    s = Solver()


    rsi = BitVec('rsi', 256)
    rdx = BitVec('rdx', 256)


    s.add(ULT(rsi, p256))
    s.add(ULT(rdx, p256))


    assembly_result = Fr_subl1ms2m_assembly_semantics(rsi, rdx)


    field_result = Fr_subl1ms2m_field_semantics(rsi, rdx)


    asm_calc = Extract(319, 64, assembly_result)
    field_calc = Extract(319, 64, field_result)


    consistency = asm_calc == field_calc
    s.add(Not(consistency))

    res = s.check()
    return res


def comprehensive_Fr_subl1ms2m_verification():
    """
    Comprehensive verification of Fr_subl1ms2m
    """
    result = verify_Fr_subl1ms2m_consistency()
    return result == unsat


if __name__ == '__main__':
    start_time = time.time()
    all_passed = comprehensive_Fr_subl1ms2m_verification()
    end_time = time.time()

    print(f"\n=== Verifying Fr_subl1ms2m ===", flush=True)
    print(f"Fr_subl1ms2m: {'✓ UNSAT' if all_passed else '✗ FAILED'}", flush=True)
    print(f'Total run time = {end_time - start_time}s')
