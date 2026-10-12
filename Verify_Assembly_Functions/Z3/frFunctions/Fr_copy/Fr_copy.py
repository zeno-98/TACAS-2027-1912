import time
from z3 import *


def fr_copy_semantics(s):
    """
    Semantics of Fr_copy
    Copy five 64-bit limbs
    """
    s0, s1, s2, s3, s4 = s

    rax = s0
    d0 = rax

    rax = s1
    d1 = rax

    rax = s2
    d2 = rax

    rax = s3
    d3 = rax

    rax = s4
    d4 = rax

    return (d0, d1, d2, d3, d4)


def prove_fr_copy():
    """
    Prove: For any 5 64-bit limbs, after copy d[i] == s[i]
    """
    s0, s1, s2, s3, s4 = BitVecs('s0 s1 s2 s3 s4', 64)
    d0, d1, d2, d3, d4 = fr_copy_semantics((s0, s1, s2, s3, s4))

    solver = Solver()

    solver.add(Or(d0 != s0, d1 != s1, d2 != s2, d3 != s3, d4 != s4))
    res = solver.check()

    return res


if __name__ == "__main__":
    start_time = time.time()
    result = prove_fr_copy()
    end_time = time.time()

    print(f"\n=== Verifying Fr_copy ===", flush=True)
    print(f"Fr_copy: {'✓ UNSAT' if result == unsat else f'✗ {result}'}", flush=True)
    print(f'Total run time = {end_time - start_time}s')
