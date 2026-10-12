import time
from z3 import *
from asmCommands.ASMCommands import *


def prove_fr_rawR3():
    """
    Verify that Fr_rawR3 constant is equal to R^3 mod p
    R^3 is used in Montgomery multiplication
    R = 2^256 mod p
    R^3 = (R * R * R) mod p
    """
    s0, s1, s2, s3 = BitVecs('s0 s1 s2 s3', 64)
    s0 = BitVecVal(0x5e94d8e1b4bf0040, 64)
    s1 = BitVecVal(0x2a489cbe1cfbb6b8, 64)
    s2 = BitVecVal(0x893cc664a19fcfed, 64)
    s3 = BitVecVal(0x0cf8594b7fcc657c, 64)

    solver = Solver()
    value = mk256(s0, s1, s2, s3)

    r = 6350874878119819312338956282401532410528162663560392320966563075034087161851
    p = 21888242871839275222246405745257275088548364400416034343698204186575808495617

    R3 = (r * r * r) % p

    R3Bv = BitVecVal(R3, 256)

    solver.add(value != R3Bv)
    res = solver.check()

    return res


if __name__ == "__main__":
    start_time = time.time()
    result = prove_fr_rawR3()
    end_time = time.time()

    print(f"\n=== Verifying Fr_rawR3 ===", flush=True)
    print(f"Fr_rawR3: {'✓ UNSAT' if result == unsat else f'✗ {result}'}", flush=True)
    print(f'Total run time = {end_time - start_time}s')
