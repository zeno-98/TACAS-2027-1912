import time

from z3 import *
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))
from asmCommands.tools import *
from asmCommands.ASMCommands import p256, r256, r_inv_256


def Verify_Fr_lor():
    """
    Verify the correctness of Fr_lor assembly function
    Assembly semantics: Logical OR of two field elements
    Returns 1 if at least one is true (non-zero), 0 otherwise
    """

    s = Solver()


    rdi = BitVec('rdi', byte2bit(40))
    rsi = BitVec('rsi', byte2bit(40))
    rdx = BitVec('rdx', byte2bit(40))
    rcx = BitVec('rcx', REGISTER_SIZE)
    r8 = BitVec('r8', REGISTER_SIZE)


    A_rax = [BitVec(f'A_rax_{i}', REGISTER_SIZE) for i in range(5)]

    A_ret0 = r8 == 0
    A_ret1 = r8 == 1


    s.add(A_rax[0] == extract_8_bytes(rsi, 0))

    A_jc_condition = extract_highest_bit(A_rax[0]) == 1


    A_not_jc = And(Implies(extract_n_bytes(A_rax[0], 0, 4) == 0, A_ret0),
                   Implies(extract_n_bytes(A_rax[0], 0, 4) != 0, A_ret1))

    s.add(Implies(Not(A_jc_condition), A_not_jc))


    A_step4 = And(A_rax[4] == extract_8_bytes(rsi, 32),
                  Implies(A_rax[4] != 0, A_ret1),
                  Implies(A_rax[4] == 0, A_ret0))

    A_step3 = And(A_rax[3] == extract_8_bytes(rsi, 24),
                  Implies(A_rax[3] != 0, A_ret1),
                  Implies(A_rax[3] == 0, A_step4))

    A_step2 = And(A_rax[2] == extract_8_bytes(rsi, 16),
                  Implies(A_rax[2] != 0, A_ret1),
                  Implies(A_rax[2] == 0, A_step3))

    A_step1 = And(A_rax[1] == extract_8_bytes(rsi, 8),
                  Implies(A_rax[1] != 0, A_ret1),
                  Implies(A_rax[1] == 0, A_step2))

    s.add(Implies(A_jc_condition, A_step1))


    B_rax = [BitVec(f'B_rax_{i}', REGISTER_SIZE) for i in range(5)]

    B_ret0 = rcx == 0
    B_ret1 = rcx == 1


    s.add(B_rax[0] == extract_8_bytes(rdx, 0))

    B_jc_condition = extract_highest_bit(B_rax[0]) == 1


    B_not_jc = And(Implies(extract_n_bytes(B_rax[0], 0, 4) == 0, B_ret0),
                   Implies(extract_n_bytes(B_rax[0], 0, 4) != 0, B_ret1))

    s.add(Implies(Not(B_jc_condition), B_not_jc))


    B_step4 = And(B_rax[4] == extract_8_bytes(rdx, 32),
                  Implies(B_rax[4] != 0, B_ret1),
                  Implies(B_rax[4] == 0, B_ret0))

    B_step3 = And(B_rax[3] == extract_8_bytes(rdx, 24),
                  Implies(B_rax[3] != 0, B_ret1),
                  Implies(B_rax[3] == 0, B_step4))

    B_step2 = And(B_rax[2] == extract_8_bytes(rdx, 16),
                  Implies(B_rax[2] != 0, B_ret1),
                  Implies(B_rax[2] == 0, B_step3))

    B_step1 = And(B_rax[1] == extract_8_bytes(rdx, 8),
                  Implies(B_rax[1] != 0, B_ret1),
                  Implies(B_rax[1] == 0, B_step2))

    s.add(Implies(B_jc_condition, B_step1))

    rcx_done = rcx | r8
    s.add(extract_8_bytes(rdi, 0) == rcx_done)


    A_s = extract_nst_bit(rsi, 63) == 0
    A_l = extract_nst_bit(rsi, 63) == 1

    A_s_0 = extract_n_bytes(rsi, 0, 4) == 0
    A_s_1 = extract_n_bytes(rsi, 0, 4) != 0

    A_l_0 = extract_n_bytes(rsi, 8, 32) == 0
    A_l_1 = extract_n_bytes(rsi, 8, 32) != 0

    B_s = extract_nst_bit(rdx, 63) == 0
    B_l = extract_nst_bit(rdx, 63) == 1

    B_s_0 = extract_n_bytes(rdx, 0, 4) == 0
    B_s_1 = extract_n_bytes(rdx, 0, 4) != 0

    B_l_0 = extract_n_bytes(rdx, 8, 32) == 0
    B_l_1 = extract_n_bytes(rdx, 8, 32) != 0

    ret0 = extract_n_bytes(rdi, 0, 4) == 0
    ret1 = extract_n_bytes(rdi, 0, 4) == 1

    target_ss = And(Implies(And(A_s_0, B_s_0), ret0),
                    Implies(And(A_s_1, B_s_0), ret1),
                    Implies(And(A_s_0, B_s_1), ret1),
                    Implies(And(A_s_1, B_s_1), ret1))

    target_sl = And(Implies(And(A_s_0, B_l_0), ret0),
                    Implies(And(A_s_1, B_l_0), ret1),
                    Implies(And(A_s_0, B_l_1), ret1),
                    Implies(And(A_s_1, B_l_1), ret1))

    target_ls = And(Implies(And(A_l_0, B_s_0), ret0),
                    Implies(And(A_l_1, B_s_0), ret1),
                    Implies(And(A_l_0, B_s_1), ret1),
                    Implies(And(A_l_1, B_s_1), ret1))

    target_ll = And(Implies(And(A_l_0, B_l_0), ret0),
                    Implies(And(A_l_1, B_l_0), ret1),
                    Implies(And(A_l_0, B_l_1), ret1),
                    Implies(And(A_l_1, B_l_1), ret1))

    target = And(Implies(And(A_s, B_s), target_ss),
                 Implies(And(A_s, B_l), target_sl),
                 Implies(And(A_l, B_s), target_ls),
                 Implies(And(A_l, B_l), target_ll))

    s.add(Not(target))

    res = s.check()

    return res


if __name__ == '__main__':
    start_time = time.time()
    result = Verify_Fr_lor()
    end_time = time.time()

    print(f"\n=== Verifying Fr_lor ===", flush=True)
    print(f"Fr_lor: {'✓ UNSAT' if result == unsat else f'✗ {result}'}", flush=True)
    print(f'Total run time = {end_time - start_time}s')
