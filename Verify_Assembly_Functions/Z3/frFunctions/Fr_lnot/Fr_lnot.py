import time

from z3 import *
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))
from asmCommands.tools import *
from asmCommands.ASMCommands import p256, r256, r_inv_256

def Verify_Fr_lnot():
    """
    Verify the correctness of Fr_lnot assembly function
    Assembly semantics: Logical NOT of a field element
    Returns 1 if false (zero), 0 if true (non-zero)
    """

    s = Solver()


    rax = [BitVec(f'rax_{i}', REGISTER_SIZE) for i in range(5)]
    rdi = BitVec('rdi', byte2bit(40))
    rsi = BitVec('rsi', byte2bit(40))
    rcx = BitVec('rcx', REGISTER_SIZE)

    ret0 = rcx == 0
    ret1 = rcx == 1


    s.add(rax[0] == extract_8_bytes(rsi, 0))

    jc_condition = extract_highest_bit(rax[0]) == 1


    not_jc = And(Implies(extract_n_bytes(rax[0], 0, 4) == 0, ret0),
                 Implies(extract_n_bytes(rax[0], 0, 4) != 0, ret1))

    s.add(Implies(Not(jc_condition), not_jc))


    step4 = And(rax[4] == extract_8_bytes(rsi, 32),
                Implies(rax[4] != 0, ret1),
                Implies(rax[4] == 0, ret0))

    step3 = And(rax[3] == extract_8_bytes(rsi, 24),
                Implies(rax[3] != 0, ret1),
                Implies(rax[3] == 0, step4))

    step2 = And(rax[2] == extract_8_bytes(rsi, 16),
                Implies(rax[2] != 0, ret1),
                Implies(rax[2] == 0, step3))

    step1 = And(rax[1] == extract_8_bytes(rsi, 8),
                Implies(rax[1] != 0, ret1),
                Implies(rax[1] == 0, step2))

    s.add(Implies(jc_condition, step1))

    done = And(Implies(rcx == 0, extract_8_bytes(rdi, 0) == 1),
               Implies(rcx == 1, extract_8_bytes(rdi, 0) == 0))
    s.add(done)


    target_s = And(Implies(extract_n_bytes(rsi, 0, 4) == 0, extract_n_bytes(rdi, 0, 4) == 1),
                   Implies(extract_n_bytes(rsi, 0, 4) != 0, extract_n_bytes(rdi, 0, 4) == 0))
    target_l = And(Implies(extract_n_bytes(rsi, 8, 32) == 0, extract_n_bytes(rdi, 0,4) == 1),
                   Implies(extract_n_bytes(rsi, 8, 32) != 0, extract_n_bytes(rdi, 0,4) == 0))
    target = And(Implies(extract_nst_bit(rsi, 63) == 0, target_s),
                 Implies(extract_nst_bit(rsi, 63) == 1, target_l))

    s.add(Not(target))

    res = s.check()

    return res


if __name__ == '__main__':
    start_time = time.time()
    result = Verify_Fr_lnot()
    end_time = time.time()

    print(f"\n=== Verifying Fr_lnot ===", flush=True)
    print(f"Fr_lnot: {'✓ UNSAT' if result == unsat else f'✗ {result}'}", flush=True)
    print(f'Total run time = {end_time - start_time}s')
