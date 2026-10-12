import time
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))
from asmCommands.tools import *


def Fr_rawIsZero():
    """
    Verify the correctness of Fr_rawIsZero assembly function
    Assembly semantics: Check if a 256-bit value is zero
    Returns 1 if zero, 0 if not zero
    """

    s = Solver()

    rdi = BitVec('rdi', byte2bit(32))
    rax0 = BitVec('rax0', byte2bit(32))
    rax1 = BitVec('rax1', byte2bit(32))

    ret1 = rax1 == 1
    ret0 = rax1 == rax0 ^ rax0

    step3 = And(Implies(extract_8_bytes(rdi, 24) != 0, ret0),
                Implies(extract_8_bytes(rdi, 24) == 0, ret1))

    step2 = And(Implies(extract_8_bytes(rdi, 16) != 0, ret0),
                Implies(extract_8_bytes(rdi, 16) == 0, step3))

    step1 = And(Implies(extract_8_bytes(rdi, 8) != 0, ret0),
                Implies(extract_8_bytes(rdi, 8) == 0, step2))

    step0 = And(Implies(extract_8_bytes(rdi, 0) != 0, ret0),
                Implies(extract_8_bytes(rdi, 0) == 0, step1))

    s.add(step0)


    target = And(Implies(rdi == 0, rax1 == 1), Implies(rdi != 0, rax1 == 0))

    s.add(Not(target))

    res = s.check()

    return res


if __name__ == '__main__':
    start_time = time.time()
    result = Fr_rawIsZero()
    end_time = time.time()

    print(f"\n=== Verifying Fr_rawIsZero ===", flush=True)
    print(f"Fr_rawIsZero: {'✓ UNSAT' if result == unsat else f'✗ {result}'}", flush=True)
    print(f'Total run time = {end_time - start_time}s')
