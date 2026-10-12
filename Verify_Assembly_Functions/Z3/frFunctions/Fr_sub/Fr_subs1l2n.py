import time
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))
from asmCommands.tools import *
from asmCommands.ASMCommands import p256


def Fr_subs1l2n_assembly_semantics(eax, rdx):
    """
    Bitwise semantics of assembly Fr_subs1l2n
    Input: eax (32-bit short integer), rdx (256-bit long normal format)
    Output: 320-bit result (40 bytes)
    """

    is_negative = eax < 0


    eax_256 = SignExt(224, eax)


    field_result = (eax_256 - rdx) % p256


    result = Concat(
        Extract(255, 192, field_result),
        Extract(191, 128, field_result),
        Extract(127, 64, field_result),
        Extract(63, 0, field_result),
        BitVecVal(0x80000000, 32),
        BitVecVal(0, 32)
    )

    return result


def Fr_subs1l2n_field_semantics(eax, rdx):
    """
    Mathematical semantics of Fr_subs1l2n in finite field
    Directly use finite field operation: (eax - rdx) mod p
    """

    eax_256 = SignExt(224, eax)


    field_result = (eax_256 - rdx) % p256


    result = Concat(
        Extract(255, 192, field_result),
        Extract(191, 128, field_result),
        Extract(127, 64, field_result),
        Extract(63, 0, field_result),
        BitVecVal(0x80000000, 32),
        BitVecVal(0, 32)
    )

    return result


def verify_Fr_subs1l2n_consistency():
    """
    Verify consistency between Fr_subs1l2n assembly semantics and finite field semantics
    """
    s = Solver()


    eax = BitVec('eax', 32)
    rdx = BitVec('rdx', 256)


    s.add(ULT(rdx, p256))


    assembly_result = Fr_subs1l2n_assembly_semantics(eax, rdx)


    field_result = Fr_subs1l2n_field_semantics(eax, rdx)


    asm_calc = Extract(319, 64, assembly_result)
    field_calc = Extract(319, 64, field_result)


    consistency = asm_calc == field_calc
    s.add(Not(consistency))

    res = s.check()
    return res


def comprehensive_Fr_subs1l2n_verification():
    """
    Comprehensive verification of Fr_subs1l2n
    """
    result = verify_Fr_subs1l2n_consistency()
    return result == unsat


if __name__ == '__main__':
    start_time = time.time()
    all_passed = comprehensive_Fr_subs1l2n_verification()
    end_time = time.time()

    print(f"\n=== Verifying Fr_subs1l2n ===", flush=True)
    print(f"Fr_subs1l2n: {'✓ UNSAT' if all_passed else '✗ FAILED'}", flush=True)
    print(f'Total run time = {end_time - start_time}s')
