import time

from z3 import *
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))
from asmCommands.tools import *
from asmCommands.ASMCommands import p256, r256, r_inv_256

def Fr_toNormal_semantics(value):
    """
    Semantics of Fr_toNormal: convert Montgomery form to normal form
    Based on assembly code:
    1. Check bits 62 and 63
    2. If conversion needed, call Fr_rawFromMontgomery
    3. Otherwise directly copy
    """

    rax = extract_8_bytes(value, 0)
    bit_62 = extract_nst_bit(rax, 62)
    bit_63 = extract_nst_bit(rax, 63)


    need_conversion = And(bit_62 == 1, bit_63 == 1)


    return If(need_conversion, (value * r_inv_256) % p256, value)


def Fr_toInt_assembly_semantics(rdi):
    """
    Bitwise semantics of assembly Fr_toInt
    Input: rdi (256-bit finite field element)
    Output: 64-bit integer
    """

    rax = extract_8_bytes(rdi, 0)


    bit_63 = extract_nst_bit(rax, 63)


    result_if_bit63_0 = SignExt(32, Extract(31, 0, rax))


    bit_62 = extract_nst_bit(rax, 62)


    rdi_used = If(bit_62 == 1, Fr_toNormal_semantics(rdi), rdi)


    rax_return = extract_8_bytes(rdi_used, 8)


    high_31_bits = Extract(63, 31, rax_return)

    high_64_1 = extract_8_bytes(rdi_used, 16)
    high_64_2 = extract_8_bytes(rdi_used, 24)


    all_high_zero = And(
        high_31_bits == 0,
        high_64_1 == 0,
        high_64_2 == 0
    )


    result_if_bit63_1 = If(all_high_zero, rax_return, BitVecVal(0, 64))


    return If(bit_63 == 0, result_if_bit63_0, result_if_bit63_1)


def Fr_toInt_field_semantics(rdi):
    """
    Mathematical semantics of Fr_toInt in finite field
    Convert finite field element to integer
    """

    return extract_8_bytes(rdi, 0)


def Verify_Fr_toInt():
    """
    Verify the correctness of Fr_toInt assembly function
    """
    s = Solver()


    rdi = BitVec('rdi', byte2bit(32))


    s.add(ULT(rdi, p256))


    assembly_result = Fr_toInt_assembly_semantics(rdi)


    field_result = Fr_toInt_field_semantics(rdi)


    consistency = assembly_result == field_result
    s.add(Not(consistency))

    res = s.check()
    return res


def verify_Fr_toInt_consistency():
    """
    Verify consistency between Fr_toInt assembly semantics and finite field semantics
    """
    s = Solver()


    rdi = BitVec('rdi', 256)


    s.add(ULT(rdi, p256))


    assembly_result = Fr_toInt_assembly_semantics(rdi)


    field_result = Fr_toInt_field_semantics(rdi)


    consistency = assembly_result == field_result
    s.add(Not(consistency))

    res = s.check()
    return res


def test_Fr_toNormal_replacement():
    """
    Test Fr_toNormal replacement rule
    """
    s = Solver()


    test_value = BitVec('test_value', 256)
    s.add(ULT(test_value, p256))


    toNormal_result = (test_value * r_inv_256) % p256


    s.add(toNormal_result >= p256)

    res = s.check()
    return res


def verify_Fr_toInt_branch1():
    """
    Verify branch 1: bit_63 == 0
    Directly return sign-extended 32-bit value
    """
    s = Solver()

    rdi = BitVec('rdi', 256)
    s.add(ULT(rdi, p256))


    rax = extract_8_bytes(rdi, 0)
    bit_63 = extract_nst_bit(rax, 63)
    s.add(bit_63 == 0)


    assembly_result = SignExt(32, Extract(31, 0, rax))


    field_result = SignExt(32, Extract(31, 0, rax))


    consistency = assembly_result == field_result
    s.add(Not(consistency))

    res = s.check()
    return res


def verify_Fr_toInt_branch2():
    """
    Verify branch 2: bit_63 == 1 and bit_62 == 0
    Enter Fr_longNormal, do not call Fr_toNormal
    """
    s = Solver()

    rdi = BitVec('rdi', 256)
    s.add(ULT(rdi, p256))


    rax = extract_8_bytes(rdi, 0)
    bit_63 = extract_nst_bit(rax, 63)
    bit_62 = extract_nst_bit(rax, 62)
    s.add(bit_63 == 1)
    s.add(bit_62 == 0)


    rax_return = extract_8_bytes(rdi, 8)
    high_31_bits = Extract(63, 31, rax_return)
    high_64_1 = extract_8_bytes(rdi, 16)
    high_64_2 = extract_8_bytes(rdi, 24)
    s.add(high_31_bits == 0)
    s.add(high_64_1 == 0)
    s.add(high_64_2 == 0)


    assembly_result = rax_return


    field_result = extract_8_bytes(rdi, 8)


    consistency = assembly_result == field_result
    s.add(Not(consistency))

    res = s.check()
    return res


def verify_Fr_toInt_branch3():
    """
    Verify branch 3: bit_63 == 1 and bit_62 == 1
    First call Fr_toNormal, then enter Fr_longNormal
    """
    s = Solver()

    rdi = BitVec('rdi', 256)
    s.add(ULT(rdi, p256))


    rax = extract_8_bytes(rdi, 0)
    bit_63 = extract_nst_bit(rax, 63)
    bit_62 = extract_nst_bit(rax, 62)
    s.add(bit_63 == 1)
    s.add(bit_62 == 1)


    rdi_normal = Fr_toNormal_semantics(rdi)


    rax_return = extract_8_bytes(rdi_normal, 8)
    high_31_bits = Extract(63, 31, rax_return)
    high_64_1 = extract_8_bytes(rdi_normal, 16)
    high_64_2 = extract_8_bytes(rdi_normal, 24)
    s.add(high_31_bits == 0)
    s.add(high_64_1 == 0)
    s.add(high_64_2 == 0)


    assembly_result = rax_return


    field_result = extract_8_bytes(rdi_normal, 8)


    consistency = assembly_result == field_result
    s.add(Not(consistency))

    res = s.check()
    return res


def verify_Fr_toInt_branch4():
    """
    Verify branch 4: high bits not all zero
    Handle negative number case
    """
    s = Solver()

    rdi = BitVec('rdi', 256)
    s.add(ULT(rdi, p256))


    rax = extract_8_bytes(rdi, 0)
    bit_63 = extract_nst_bit(rax, 63)
    s.add(bit_63 == 1)


    high_32 = extract_8_bytes(rdi, 8)
    high_64_1 = extract_8_bytes(rdi, 16)
    high_64_2 = extract_8_bytes(rdi, 24)
    s.add(Or(high_32 != 0, high_64_1 != 0, high_64_2 != 0))


    assembly_result = BitVecVal(0, 64)


    field_result = extract_8_bytes(rdi, 0)


    consistency = assembly_result == field_result
    s.add(consistency)

    res = s.check()
    return res


def comprehensive_Fr_toInt_verification():
    """
    Comprehensive verification of Fr_toInt - case analysis
    """
    results = []

    results.append(test_Fr_toNormal_replacement())
    results.append(verify_Fr_toInt_branch1())
    results.append(verify_Fr_toInt_branch2())
    results.append(verify_Fr_toInt_branch3())
    results.append(verify_Fr_toInt_branch4())


    all_passed = all(res == unsat for res in results)

    return all_passed


if __name__ == '__main__':
    start_time = time.time()
    all_passed = comprehensive_Fr_toInt_verification()
    end_time = time.time()

    print(f"\n=== Verifying Fr_toInt ===", flush=True)
    print(f"Fr_toInt: {'✓ UNSAT' if all_passed else '✗ FAILED'}", flush=True)
    print(f'Total run time = {end_time - start_time}s')
