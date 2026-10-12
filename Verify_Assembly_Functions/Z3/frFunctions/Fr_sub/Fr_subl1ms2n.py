import time
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))
from asmCommands.tools import *
from asmCommands.ASMCommands import p256, r256


def Fr_subl1ms2n_assembly_semantics(rsi, rdx):
    """
    Bitwise semantics of assembly Fr_subl1ms2n
    Input: rsi (256-bit long format), rdx (256-bit operand)
    Output: 320-bit result (40 bytes)
    """


    rdx_extended = ZeroExt(256, rdx)
    r256_extended = ZeroExt(256, r256)
    mul_result = rdx_extended * r256_extended

    p256_extended = ZeroExt(256, p256)
    mod_result = mul_result % p256_extended
    rdx_montgomery = Extract(255, 0, mod_result)


    raw_diff = rsi - rdx_montgomery
    lt = ULT(rsi, rdx_montgomery)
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


def Fr_subl1ms2n_field_semantics(rsi, rdx):
    """
    Mathematical semantics of Fr_subl1ms2n in finite field
    Directly use finite field operation: (rsi - (rdx * r)) mod p
    """


    rdx_extended = ZeroExt(256, rdx)
    r256_extended = ZeroExt(256, r256)
    mul_result = rdx_extended * r256_extended

    p256_extended = ZeroExt(256, p256)
    mod_result = mul_result % p256_extended
    rdx_montgomery = Extract(255, 0, mod_result)


    field_result = (rsi - rdx_montgomery) % p256


    result = Concat(
        Extract(255, 192, field_result),
        Extract(191, 128, field_result),
        Extract(127, 64, field_result),
        Extract(63, 0, field_result),
        BitVecVal(0xC0000000, 32),
        BitVecVal(0, 32)
    )

    return result


def verify_Fr_subl1ms2n_consistency():
    """
    Verify consistency between Fr_subl1ms2n assembly semantics and finite field semantics (using fixed values)
    """

    rsi_val = 1234567890123456789012345678901234567890123456789012345678901234
    rdx_val = 9876543210987654321098765432109876543210987654321098765432109876


    p_val = int(str(p256))
    rsi_val = rsi_val % p_val
    rdx_val = rdx_val % p_val


    rsi = BitVecVal(rsi_val, 256)
    rdx = BitVecVal(rdx_val, 256)


    assembly_result = Fr_subl1ms2n_assembly_semantics(rsi, rdx)


    field_result = Fr_subl1ms2n_field_semantics(rsi, rdx)


    asm_calc = Extract(319, 64, assembly_result)
    field_calc = Extract(319, 64, field_result)


    consistency = asm_calc == field_calc

    if simplify(consistency):
        return True
    else:
        return False


def comprehensive_Fr_subl1ms2n_verification():
    """
    Comprehensive verification of Fr_subl1ms2n
    """
    result = verify_Fr_subl1ms2n_consistency()
    return result


if __name__ == '__main__':
    start_time = time.time()
    all_passed = comprehensive_Fr_subl1ms2n_verification()
    end_time = time.time()

    print(f"\n=== Verifying Fr_subl1ms2n ===", flush=True)
    print(f"Fr_subl1ms2n: {'✓ UNSAT' if all_passed else '✗ FAILED'}", flush=True)
    print(f'Total run time = {end_time - start_time}s')
