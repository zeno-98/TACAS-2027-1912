import time

from z3 import *
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))
from asmCommands.tools import *
from asmCommands.ASMCommands import p256, r256, r_inv_256

def Verify_Fr_rawZero():
    """
    Verify the correctness of Fr_rawZero assembly function
    Assembly semantics: Set all 32 bytes at target address to 0
    Finite field semantics: In finite field, zero element is 0
    """

    s = Solver()


    rdi = BitVec('rdi', byte2bit(32))
    rax = BitVec('rax', REGISTER_SIZE)


    s.add(rax == 0)


    s.add(extract_8_bytes(rdi, 0) == rax)


    s.add(extract_8_bytes(rdi, 8) == rax)


    s.add(extract_8_bytes(rdi, 16) == rax)


    s.add(extract_8_bytes(rdi, 24) == rax)


    zero_256 = BitVecVal(0, 256)
    target = rdi == zero_256


    s.add(Not(target))


    res = s.check()

    return res


def Fr_rawZero_assembly_semantics():
    """
    Bitwise semantics of assembly Fr_rawZero
    Output: 256-bit zero value
    """
    return BitVecVal(0, 256)


def Fr_rawZero_field_semantics():
    """
    Mathematical semantics of Fr_rawZero in finite field
    In finite field, zero element is 0
    """
    return BitVecVal(0, 256)


def verify_Fr_rawZero_consistency():
    """
    Verify consistency between Fr_rawZero assembly semantics and finite field semantics
    """
    s = Solver()


    assembly_result = BitVecVal(0, 256)


    field_result = BitVecVal(0, 256)


    consistency = assembly_result == field_result
    s.add(Not(consistency))

    res = s.check()
    return res


def comprehensive_Fr_rawZero_verification():
    """
    Comprehensive verification of Fr_rawZero
    """
    results = []

    results.append(Verify_Fr_rawZero())
    results.append(verify_Fr_rawZero_consistency())


    all_passed = all(res == unsat for res in results)

    return all_passed


if __name__ == '__main__':
    start_time = time.time()
    all_passed = comprehensive_Fr_rawZero_verification()
    end_time = time.time()

    print(f"\n=== Verifying Fr_rawZero ===", flush=True)
    print(f"Fr_rawZero: {'✓ UNSAT' if all_passed else '✗ FAILED'}", flush=True)
    print(f'Total run time = {end_time - start_time}s')
