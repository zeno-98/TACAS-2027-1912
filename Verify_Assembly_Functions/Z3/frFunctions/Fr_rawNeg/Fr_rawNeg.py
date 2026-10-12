import time
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))
from asmCommands.tools import *


def Verify_Fr_rawNeg():
    """
    Verify the correctness of Fr_rawNeg assembly function
    Assembly semantics: Compute negation in finite field
    rdi <= Pointer to the long data of result
    rsi <= Pointer to the long data of element 1
    [rdi] = - [rsi] mod p
    """

    s = Solver()

    rsi = BitVec('rsi', byte2bit(32))
    rdi = BitVec('rdi', byte2bit(32))
    rax0 = BitVec('rax0', byte2bit(8))
    rax1 = BitVec('rax1', byte2bit(8))

    q = BitVec('q', byte2bit(32))


    s.add(z3.UGT(q, rsi))

    s.add(rax1 == rax0 ^ rax0)

    zero_case = And(extract_8_bytes(rdi, 0) == rax1,
                    extract_8_bytes(rdi, 8) == rax1,
                    extract_8_bytes(rdi, 16) == rax1,
                    extract_8_bytes(rdi, 24) == rax1)

    neg_rax = [BitVec(f'neg_rax_{i}', REGISTER_SIZE) for i in range(11)]
    cf = [BitVec(f'cf_{i}', REGISTER_SIZE + 1) for i in range(3)]
    temp_l = [BitVec(f'temp_l_{i}', REGISTER_SIZE + 1) for i in range(3)]
    temp_r = [BitVec(f'temp_r_{i}', REGISTER_SIZE + 1) for i in range(3)]


    neg_step0 = And(neg_rax[0] == extract_8_bytes(q, 0),
                    neg_rax[1] == neg_rax[0] - extract_8_bytes(rsi, 0),
                    Implies(z3.UGE(neg_rax[0], extract_8_bytes(rsi, 0)), cf[0] == 0),
                    Implies(z3.ULT(neg_rax[0], extract_8_bytes(rsi, 0)), cf[0] == 1),
                    extract_8_bytes(rdi, 0) == neg_rax[1])

    neg_step1 = And(neg_rax[2] == extract_8_bytes(q, 8),
                    neg_rax[3] == neg_rax[2] - extract_8_bytes(rsi, 8),
                    neg_rax[4] == neg_rax[3] - extract_8_bytes(cf[0], 0),
                    extract_8_bytes(temp_l[0], 0) == neg_rax[2],
                    extract_highest_bit(temp_l[0]) == 0,
                    extract_8_bytes(temp_r[0], 0) == extract_8_bytes(rsi, 8),
                    extract_highest_bit(temp_r[0]) == 0,
                    Implies(z3.UGE(temp_l[0], temp_r[0] + cf[0]), cf[1] == 0),
                    Implies(z3.ULT(temp_l[0], temp_r[0] + cf[0]), cf[1] == 1),
                    extract_8_bytes(rdi, 8) == neg_rax[4])

    neg_step2 = And(neg_rax[5] == extract_8_bytes(q, 16),
                    neg_rax[6] == neg_rax[5] - extract_8_bytes(rsi, 16),
                    neg_rax[7] == neg_rax[6] - extract_8_bytes(cf[1], 0),
                    extract_8_bytes(temp_l[1], 0) == neg_rax[5],
                    extract_highest_bit(temp_l[1]) == 0,
                    extract_8_bytes(temp_r[1], 0) == extract_8_bytes(rsi, 16),
                    extract_highest_bit(temp_r[1]) == 0,
                    Implies(z3.UGE(temp_l[1], temp_r[1] + cf[1]), cf[2] == 0),
                    Implies(z3.ULT(temp_l[1], temp_r[1] + cf[1]), cf[2] == 1),
                    extract_8_bytes(rdi, 16) == neg_rax[7])

    neg_step3 = And(neg_rax[8] == extract_8_bytes(q, 24),
                    neg_rax[9] == neg_rax[8] - extract_8_bytes(rsi, 24),
                    neg_rax[10] == neg_rax[9] - extract_8_bytes(cf[2], 0),
                    extract_8_bytes(rdi, 24) == neg_rax[10])

    do_neg = And(neg_step0, neg_step1, neg_step2, neg_step3)

    s.add(do_neg)

    step3 = And(Implies(extract_8_bytes(rsi, 24) == rax1, zero_case),
                Implies(extract_8_bytes(rsi, 24) != rax1, do_neg))

    step2 = And(Implies(extract_8_bytes(rsi, 16) == rax1, step3),
                Implies(extract_8_bytes(rsi, 16) != rax1, do_neg))

    step1 = And(Implies(extract_8_bytes(rsi, 8) == rax1, step2),
                Implies(extract_8_bytes(rsi, 8) != rax1, do_neg))

    step0 = And(Implies(extract_8_bytes(rsi, 0) == rax1, step1),
                Implies(extract_8_bytes(rsi, 0) != rax1, do_neg))

    s.add(step0)


    target = And(Implies(rsi == 0, rdi == 0),
                 Implies(rsi != 0, rdi + rsi == q))


    s.add(Not(target))

    res = s.check()

    return res


if __name__ == '__main__':
    start_time = time.time()
    result = Verify_Fr_rawNeg()
    end_time = time.time()

    print(f"\n=== Verifying Fr_rawNeg ===", flush=True)
    print(f"Fr_rawNeg: {'✓ UNSAT' if result == unsat else f'✗ {result}'}", flush=True)
    print(f'Total run time = {end_time - start_time}s')
