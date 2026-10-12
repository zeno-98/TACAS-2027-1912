import time
from z3 import *
from asmCommands.ASMCommands import *


def prove_fr_R3():
    """
    Verify Fr_R3 constant is equal to R^3 mod p and is in long natural format
    R^3 is used in Montgomery multiplication
    R = 2^256 mod p
    R^3 = (R * R * R) mod p
    """
    s0_1 = BitVecVal(0, 32)
    s0_2 = BitVecVal(0x80000000, 32)

    s0 = mk64(s0_1, s0_2)
    s1 = BitVecVal(0x5e94d8e1b4bf0040, 64)
    s2 = BitVecVal(0x2a489cbe1cfbb6b8, 64)
    s3 = BitVecVal(0x893cc664a19fcfed, 64)
    s4 = BitVecVal(0x0cf8594b7fcc657c, 64)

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
    r = 6350874878119819312338956282401532410528162663560392320966563075034087161851
    p = 21888242871839275222246405745257275088548364400416034343698204186575808495617

    R3 = (r * r * r) % p

    R3Bv = BitVecVal(R3, 256)

    solver.add(value != R3Bv)
    res2 = solver.check()
    results.append(res2)
    solver.pop()


    all_passed = all(res == unsat for res in results)
    return all_passed


if __name__ == "__main__":
    start_time = time.time()
    all_passed = prove_fr_R3()
    end_time = time.time()

    print(f"\n=== Verifying Fr_R3 ===", flush=True)
    print(f"Fr_R3: {'✓ UNSAT' if all_passed else '✗ FAILED'}", flush=True)
    print(f'Total run time = {end_time - start_time}s')
