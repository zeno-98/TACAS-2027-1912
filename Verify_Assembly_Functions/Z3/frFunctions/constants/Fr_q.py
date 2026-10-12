import time
from z3 import *
from asmCommands.ASMCommands import *


def prove_fr_q():
    """
    Verify Fr_q constant is equal to p (modulus) and is in long natural format
    Checks both the format flags and the value
    """
    s0_1 = BitVecVal(0, 32)
    s0_2 = BitVecVal(0x80000000, 32)

    s0 = mk64(s0_1, s0_2)
    s1 = BitVecVal(0x43e1f593f0000001, 64)
    s2 = BitVecVal(0x2833e84879b97091, 64)
    s3 = BitVecVal(0xb85045b68181585d, 64)
    s4 = BitVecVal(0x30644e72e131a029, 64)

    solver = Solver()
    results = []

    solver.push()
    isMong = Extract(30, 30, s0_2)
    isLong = Extract(31, 31, s0_2)
    target = And(isMong == 0, isLong == 1)
    solver.add(Not(target))
    res1 = solver.check()
    results.append(res1)
    solver.pop()

    solver.push()
    value = mk256(s1, s2, s3, s4)
    solver.add(value != p256)
    res2 = solver.check()
    results.append(res2)
    solver.pop()


    all_passed = all(res == unsat for res in results)
    return all_passed


if __name__ == "__main__":
    start_time = time.time()
    all_passed = prove_fr_q()
    end_time = time.time()

    print(f"\n=== Verifying Fr_q ===", flush=True)
    print(f"Fr_q: {'✓ UNSAT' if all_passed else '✗ FAILED'}", flush=True)
    print(f'Total run time = {end_time - start_time}s')
