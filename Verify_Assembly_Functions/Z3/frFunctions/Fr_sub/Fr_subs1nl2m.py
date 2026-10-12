import time
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))
from asmCommands.tools import *
from asmCommands.ASMCommands import p256, r256


def Fr_subs1nl2m_assembly_semantics(rsi_montgomery, rdx):
    """
    Bitwise semantics of assembly Fr_subs1nl2m
    Input: rsi_montgomery (256-bit format), rdx (256-bit long Montgomery format)
    Output: 320-bit result (40 bytes)
    """


    raw_diff = rsi_montgomery - rdx
    lt = ULT(rsi_montgomery, rdx)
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


def Fr_subs1nl2m_field_semantics(rsi_montgomery, rdx):
    """
    Mathematical semantics of Fr_subs1nl2m in finite field
    Long normal format - Long Montgomery format = (rsi_montgomery - rdx) mod p
    """

    field_result = (rsi_montgomery - rdx) % p256

    result = Concat(
        Extract(255, 192, field_result),
        Extract(191, 128, field_result),
        Extract(127, 64, field_result),
        Extract(63, 0, field_result),
        BitVecVal(0xC0000000, 32),
        BitVecVal(0, 32)
    )

    return result


def verify_Fr_subs1nl2m_unified():
    """
    Unified verification without distinguishing values, with timeout
    """
    s = Solver()


    s.set("timeout", 30000)

    rsi_montgomery = BitVec('rsi_montgomery', 256)
    rdx = BitVec('rdx', 256)


    s.add(ULT(rsi_montgomery, p256))
    s.add(ULT(rdx, p256))


    assembly_result = Fr_subs1nl2m_assembly_semantics(rsi_montgomery, rdx)


    field_result = Fr_subs1nl2m_field_semantics(rsi_montgomery, rdx)


    consistency = assembly_result == field_result
    s.add(Not(consistency))

    res = s.check()
    return res


def comprehensive_Fr_subs1nl2m_verification():
    """
    Comprehensive verification of Fr_subs1nl2m
    """
    result = verify_Fr_subs1nl2m_unified()
    return result == unsat


if __name__ == '__main__':
    start_time = time.time()
    all_passed = comprehensive_Fr_subs1nl2m_verification()
    end_time = time.time()

    print(f"\n=== Verifying Fr_subs1nl2m ===", flush=True)
    print(f"Fr_subs1nl2m: {'✓ UNSAT' if all_passed else '✗ FAILED'}", flush=True)
    print(f'Total run time = {end_time - start_time}s')
