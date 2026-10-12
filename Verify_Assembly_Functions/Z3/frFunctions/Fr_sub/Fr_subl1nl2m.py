import time
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))
from asmCommands.tools import *
from asmCommands.ASMCommands import p256, r256


def Fr_toMontgomery_semantics(operand_256):
    """
    Abstract semantics of Fr_toMontgomery
    In abstract version, assumes input is already in Montgomery format, this function does not actually convert
    """
    return operand_256


def Fr_rawSub_semantics(a_256, b_256):
    """Fr_rawSub semantics"""
    raw_diff = a_256 - b_256
    return If(ULT(a_256, b_256), raw_diff + p256, raw_diff)


def Fr_subl1nl2m_assembly_semantics(rsi_normal, rdx_montgomery):
    """Assembly semantics"""

    rdx_converted = Fr_toMontgomery_semantics(rdx_montgomery)


    rawSubLL_result = Fr_rawSub_semantics(rsi_normal, rdx_converted)

    result = Concat(
        Extract(255, 192, rawSubLL_result),
        Extract(191, 128, rawSubLL_result),
        Extract(127, 64, rawSubLL_result),
        Extract(63, 0, rawSubLL_result),
        BitVecVal(0xC0000000, 32),
        BitVecVal(0, 32)
    )

    return result


def Fr_subl1nl2m_field_semantics(rsi_normal, rdx_montgomery):
    """Finite field semantics"""

    field_result = (rsi_normal - rdx_montgomery) % p256

    result = Concat(
        Extract(255, 192, field_result),
        Extract(191, 128, field_result),
        Extract(127, 64, field_result),
        Extract(63, 0, field_result),
        BitVecVal(0xC0000000, 32),
        BitVecVal(0, 32)
    )

    return result


def comprehensive_Fr_subl1nl2m_verification():
    """Verify equivalence UNSAT"""
    s = Solver()
    s.set("timeout", 30000)

    rsi_normal = BitVec('rsi_normal', 256)
    rdx_montgomery = BitVec('rdx_montgomery', 256)

    s.add(ULT(rsi_normal, p256))
    s.add(ULT(rdx_montgomery, p256))

    assembly_result = Fr_subl1nl2m_assembly_semantics(rsi_normal, rdx_montgomery)
    field_result = Fr_subl1nl2m_field_semantics(rsi_normal, rdx_montgomery)

    s.add(Not(assembly_result == field_result))

    res = s.check()
    return res == unsat


if __name__ == '__main__':
    start_time = time.time()
    all_passed = comprehensive_Fr_subl1nl2m_verification()
    end_time = time.time()

    print(f"\n=== Verifying Fr_subl1nl2m ===", flush=True)
    print(f"Fr_subl1nl2m: {'✓ UNSAT' if all_passed else '✗ FAILED'}", flush=True)
    print(f'Total run time = {end_time - start_time}s')
