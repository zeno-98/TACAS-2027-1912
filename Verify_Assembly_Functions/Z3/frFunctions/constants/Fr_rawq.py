import time
from z3 import *
from asmCommands.ASMCommands import *


def prove_fr_rawq():
    """
    Verify that Fr_rawq constant is equal to p (modulus)
    Verifies the 256-bit representation of the prime modulus p
    """
    s0 = BitVecVal(0x43e1f593f0000001, 64)
    s1 = BitVecVal(0x2833e84879b97091, 64)
    s2 = BitVecVal(0xb85045b68181585d, 64)
    s3 = BitVecVal(0x30644e72e131a029, 64)

    solver = Solver()
    value = mk256(s0, s1, s2, s3)

    solver.add(value != p256)
    res = solver.check()

    return res


if __name__ == "__main__":
    start_time = time.time()
    result = prove_fr_rawq()
    end_time = time.time()

    print(f"\n=== Verifying Fr_rawq ===", flush=True)
    print(f"Fr_rawq: {'✓ UNSAT' if result == unsat else f'✗ {result}'}", flush=True)
    print(f'Total run time = {end_time - start_time}s')
