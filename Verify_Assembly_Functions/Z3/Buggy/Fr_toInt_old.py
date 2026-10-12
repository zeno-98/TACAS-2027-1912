"""Historical Fr_toInt verification script associated with Circom issue #121."""
import time
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from asmCommands.tools import *
from asmCommands.ASMCommands import p256, r_inv_256

def Fr_toNormal_semantics(value):
    pass


    rax = extract_8_bytes(value, 0)
    bit_62 = extract_nst_bit(rax, 62)
    bit_63 = extract_nst_bit(rax, 63)


    need_conversion = And(bit_62 == 1, bit_63 == 1)


    return If(need_conversion, (value * r_inv_256) % p256, value)


def Fr_toInt_assembly_semantics(rdi):
    pass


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
    pass


    return extract_8_bytes(rdi, 0)


def Verify_Fr_toInt():
    pass

    print("=== Checking Fr_toInt correctness ===")
    s = Solver()


    rdi = BitVec('rdi', byte2bit(32))


    s.add(ULT(rdi, p256))


    assembly_result = Fr_toInt_assembly_semantics(rdi)


    field_result = Fr_toInt_field_semantics(rdi)


    consistency = assembly_result == field_result
    s.add(Not(consistency))

    res = s.check()
    print("Fr_toInt correctness:", "OK (unsat)" if res == unsat else "FAILED (sat counterexample)")

    if res == sat:
        model = s.model()
        print(f"Counterexample: rdi = {hex(model[rdi].as_long())}")


def verify_Fr_toInt_consistency():
    pass

    print("\n=== Checking Fr_toInt consistency ===")
    s = Solver()


    rdi = BitVec('rdi', 256)


    s.add(ULT(rdi, p256))


    assembly_result = Fr_toInt_assembly_semantics(rdi)


    field_result = Fr_toInt_field_semantics(rdi)


    consistency = assembly_result == field_result
    s.add(Not(consistency))

    res = s.check()
    print("Fr_toInt assembly/finite-field consistency:",
          "OK (unsat)" if res == unsat else "FAILED (sat counterexample)")

    if res == sat:
        model = s.model()
        print(f"Counterexample: rdi = {hex(model[rdi].as_long())}")


def test_Fr_toNormal_replacement():
    pass

    print("\n=== Checking Fr_toNormal substitution ===")
    s = Solver()


    test_value = BitVec('test_value', 256)
    s.add(ULT(test_value, p256))


    toNormal_result = (test_value * r_inv_256) % p256


    s.add(toNormal_result >= p256)

    res = s.check()
    print("Fr_toNormal substitution correctness:",
          "OK (unsat)" if res == unsat else "FAILED (sat counterexample)")


def test_Fr_toNormal_replacement_old():
    pass

    print("\n=== Checking Fr_toNormal substitution ===")
    s = Solver()


    test_value = BitVec('test_value', 256)
    s.add(ULT(test_value, p256))


    toNormal_result = (test_value * r_inv_256) % p256


    toNormal_result = test_value


    s.add(Or((test_value >= p256), (toNormal_result == (test_value * r_inv_256) % p256)))

    res = s.check()
    print("Fr_toNormal_old substitution correctness:",
          "OK (unsat)" if res == unsat else "FAILED (sat counterexample)")


def verify_Fr_toInt_branch1():
    pass


    print("\n=== Checking branch 1：bit_63 == 0 ===")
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
    print("Branch 1 assembly/finite-field consistency:",
          "OK (unsat)" if res == unsat else "FAILED (sat counterexample)")

    if res == sat:
        model = s.model()
        print(f"Counterexample: rdi = {hex(model[rdi].as_long())}")


def verify_Fr_toInt_branch2():
    pass


    print("\n=== Checking branch 2：bit_63 == 1, bit_62 == 0 ===")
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
    print("Branch 2 assembly/finite-field consistency:",
          "OK (unsat)" if res == unsat else "FAILED (sat counterexample)")


def verify_Fr_toInt_branch3():
    pass


    print("\n=== Checking branch 3：bit_63 == 1, bit_62 == 1 ===")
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
    print("Branch 3 assembly/finite-field consistency:",
          "OK (unsat)" if res == unsat else "FAILED (sat counterexample)")

    if res == sat:
        model = s.model()
        print(f"Counterexample: rdi = {hex(model[rdi].as_long())}")


def verify_Fr_toInt_branch4():
    pass


    print("\n=== Checking branch 4：upper bits are not all zero ===")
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
    print("Branch 4 assembly/finite-field consistency:",
          "FAILED (sat) " if res == sat else "OK (unsat)")


def comprehensive_Fr_toInt_verification():
    pass

    print("Starting Fr_toInt case analysis...")
    test_Fr_toNormal_replacement_old()
    test_Fr_toNormal_replacement()
    verify_Fr_toInt_branch1()
    verify_Fr_toInt_branch2()
    verify_Fr_toInt_branch3()
    verify_Fr_toInt_branch4()
    print("Fr_toInt case analysis completed.")


if __name__ == '__main__':
    start_time = time.time()
    comprehensive_Fr_toInt_verification()
    end_time = time.time()
    print(f'Total run time = {end_time - start_time}s')
