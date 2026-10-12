import time
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))
from asmCommands.tools import *


def Verify_Fr_rawIsEq():
    """
    Verify the correctness of Fr_rawIsEq assembly function
    Assembly semantics: Compare two 256-bit values for equality
    Returns 1 if equal, 0 if not equal
    """

    s = Solver()

    rdi = BitVec('rdi', byte2bit(32))
    rsi = BitVec('rsi', byte2bit(32))
    rax = [BitVec(f'rax_{i}', REGISTER_SIZE) for i in range(5)]

    ret1 = rax[4] == 1

    step3 = And(rax[3] == extract_8_bytes(rsi, 24),
                Implies(extract_8_bytes(rdi, 24) != rax[3], rax[4] == rax[3] ^ rax[3]),
                Implies(extract_8_bytes(rdi, 24) == rax[3], ret1))

    step2 = And(rax[2] == extract_8_bytes(rsi, 16),
                Implies(extract_8_bytes(rdi, 16) != rax[2], rax[4] == rax[2] ^ rax[2]),
                Implies(extract_8_bytes(rdi, 16) == rax[2], step3))

    step1 = And(rax[1] == extract_8_bytes(rsi, 8),
                Implies(extract_8_bytes(rdi, 8) != rax[1], rax[4] == rax[1] ^ rax[1]),
                Implies(extract_8_bytes(rdi, 8) == rax[1], step2))

    step0 = And(rax[0] == extract_8_bytes(rsi, 0),
                Implies(extract_8_bytes(rdi, 0) != rax[0], rax[4] == rax[0] ^ rax[0]),
                Implies(extract_8_bytes(rdi, 0) == rax[0], step1))

    s.add(step0)


    target = And(Implies(rsi == rdi, rax[4] == 1), Implies(rsi != rdi, rax[4] == 0))

    s.add(Not(target))

    res = s.check()

    return res


if __name__ == '__main__':
    start_time = time.time()
    result = Verify_Fr_rawIsEq()
    end_time = time.time()

    print(f"\n=== Verifying Fr_rawIsEq ===", flush=True)
    print(f"Fr_rawIsEq: {'✓ UNSAT' if result == unsat else f'✗ {result}'}", flush=True)
    print(f'Total run time = {end_time - start_time}s')
