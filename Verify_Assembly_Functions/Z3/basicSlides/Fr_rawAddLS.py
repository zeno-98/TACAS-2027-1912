from asmCommands.tools import *


def Verify_Fr_rawAddLS():

    s = Solver()

    rsi = BitVec('rsi', byte2bit(32))
    rdx = BitVec('rdx', byte2bit(32))
    rdi = BitVec('rdi', byte2bit(32))

    q = BitVec('q', byte2bit(32))
    s.add(q == 0x30644e72e131a029b85045b68181585d2833e84879b9709143e1f593f0000001)
    s.add(z3.UGT(q, rsi))
    s.add(z3.UGT(q, rdx))

    s.add(extract_8_bytes(rdx, 8) == 0)
    s.add(extract_8_bytes(rdx, 16) == 0)
    s.add(extract_8_bytes(rdx, 24) == 0)

    rdi_add_temp = BitVec('rdi_add_temp', byte2bit(32))

    add_cf = [BitVec(f'add_cf_{i}', REGISTER_SIZE + 1) for i in range(4)]
    add_temp_O = [BitVec(f'add_temp_O_{i}', REGISTER_SIZE + 1) for i in range(4)]
    add_temp_A = [BitVec(f'add_temp_A_{i}', REGISTER_SIZE + 1) for i in range(4)]
    add_temp_B = [BitVec(f'add_temp_B_{i}', REGISTER_SIZE + 1) for i in range(4)]

    add_step0 = And(extract_8_bytes(add_temp_A[0], 0) == extract_8_bytes(rsi, 0),
                    extract_highest_bit(add_temp_A[0]) == 0,
                    extract_8_bytes(add_temp_B[0], 0) == extract_8_bytes(rdx, 0),
                    extract_highest_bit(add_temp_B[0]) == 0,
                    add_temp_O[0] == add_temp_A[0] + add_temp_B[0],
                    add_cf[0] == z3.LShR(add_temp_O[0], 64),
                    extract_8_bytes(rdi_add_temp, 0) == extract_8_bytes(add_temp_O[0], 0))

    add_step1 = And(extract_8_bytes(add_temp_A[1], 0) == extract_8_bytes(rsi, 8),
                    extract_highest_bit(add_temp_A[1]) == 0,
                    extract_8_bytes(add_temp_B[1], 0) == 0,
                    extract_highest_bit(add_temp_B[1]) == 0,
                    add_temp_O[1] == add_temp_A[1] + add_temp_B[1] + add_cf[0],
                    add_cf[1] == z3.LShR(add_temp_O[1], 64),
                    extract_8_bytes(rdi_add_temp, 8) == extract_8_bytes(add_temp_O[1], 0))

    add_step2 = And(extract_8_bytes(add_temp_A[2], 0) == extract_8_bytes(rsi, 16),
                    extract_highest_bit(add_temp_A[2]) == 0,
                    extract_8_bytes(add_temp_B[2], 0) == 0,
                    extract_highest_bit(add_temp_B[2]) == 0,
                    add_temp_O[2] == add_temp_A[2] + add_temp_B[2] + add_cf[1],
                    add_cf[2] == z3.LShR(add_temp_O[2], 64),
                    extract_8_bytes(rdi_add_temp, 16) == extract_8_bytes(add_temp_O[2], 0))

    add_step3 = And(extract_8_bytes(add_temp_A[3], 0) == extract_8_bytes(rsi, 24),
                    extract_highest_bit(add_temp_A[3]) == 0,
                    extract_8_bytes(add_temp_B[3], 0) == 0,
                    extract_highest_bit(add_temp_B[3]) == 0,
                    add_temp_O[3] == add_temp_A[3] + add_temp_B[3] + add_cf[2],
                    add_cf[3] == z3.LShR(add_temp_O[3], 64),
                    extract_8_bytes(rdi_add_temp, 24) == extract_8_bytes(add_temp_O[3], 0))

    add_steps = And(add_step0, add_step1, add_step2, add_step3)

    direct_end = rdi == rdi_add_temp

    sub_cf = [BitVec(f'sub_cf_{i}', REGISTER_SIZE + 1) for i in range(4)]
    sub_temp_O = [BitVec(f'sub_temp_O_{i}', REGISTER_SIZE + 1) for i in range(4)]
    sub_temp_A = [BitVec(f'sub_temp_A_{i}', REGISTER_SIZE + 1) for i in range(4)]
    sub_temp_B = [BitVec(f'sub_temp_B_{i}', REGISTER_SIZE + 1) for i in range(4)]

    sq_step_0 = And(extract_8_bytes(sub_temp_A[0], 0) == extract_8_bytes(rdi_add_temp, 0),
                    extract_highest_bit(sub_temp_A[0]) == 0,
                    extract_8_bytes(sub_temp_B[0], 0) == extract_8_bytes(q, 0),
                    extract_highest_bit(sub_temp_B[0]) == 0,
                    sub_temp_O[0] == sub_temp_A[0] - sub_temp_B[0],
                    sub_cf[0] == z3.LShR(sub_temp_O[0], 64),
                    extract_8_bytes(rdi, 0) == extract_8_bytes(sub_temp_O[0], 0))

    sq_step_1 = And(extract_8_bytes(sub_temp_A[1], 0) == extract_8_bytes(rdi_add_temp, 8),
                    extract_highest_bit(sub_temp_A[1]) == 0,
                    extract_8_bytes(sub_temp_B[1], 0) == extract_8_bytes(q, 8),
                    extract_highest_bit(sub_temp_B[1]) == 0,
                    sub_temp_O[1] == sub_temp_A[1] - sub_temp_B[1] - sub_cf[0],
                    sub_cf[1] == z3.LShR(sub_temp_O[1], 64),
                    extract_8_bytes(rdi, 8) == extract_8_bytes(sub_temp_O[1], 0))

    sq_step_2 = And(extract_8_bytes(sub_temp_A[2], 0) == extract_8_bytes(rdi_add_temp, 16),
                    extract_highest_bit(sub_temp_A[2]) == 0,
                    extract_8_bytes(sub_temp_B[2], 0) == extract_8_bytes(q, 16),
                    extract_highest_bit(sub_temp_B[2]) == 0,
                    sub_temp_O[2] == sub_temp_A[2] - sub_temp_B[2] - sub_cf[1],
                    sub_cf[2] == z3.LShR(sub_temp_O[2], 64),
                    extract_8_bytes(rdi, 16) == extract_8_bytes(sub_temp_O[2], 0))

    sq_step_3 = And(extract_8_bytes(sub_temp_A[3], 0) == extract_8_bytes(rdi_add_temp, 24),
                    extract_highest_bit(sub_temp_A[3]) == 0,
                    extract_8_bytes(sub_temp_B[3], 0) == extract_8_bytes(q, 24),
                    extract_highest_bit(sub_temp_B[3]) == 0,
                    sub_temp_O[3] == sub_temp_A[3] - sub_temp_B[3] - sub_cf[2],
                    sub_cf[3] == z3.LShR(sub_temp_O[3], 64),
                    extract_8_bytes(rdi, 24) == extract_8_bytes(sub_temp_O[3], 0))

    sq_end = And(sq_step_0, sq_step_1, sq_step_2, sq_step_3)

    compare_step_3 = And(Implies(z3.UGE(extract_8_bytes(rdi_add_temp, 0), extract_8_bytes(q, 0)), sq_end),
                         Implies(z3.ULT(extract_8_bytes(rdi_add_temp, 0), extract_8_bytes(q, 0)), direct_end))

    compare_step_2 = And(Implies(z3.UGT(extract_8_bytes(rdi_add_temp, 8), extract_8_bytes(q, 8)), sq_end),
                         Implies(z3.ULT(extract_8_bytes(rdi_add_temp, 8), extract_8_bytes(q, 8)), direct_end),
                         Implies(extract_8_bytes(rdi_add_temp, 8) == extract_8_bytes(q, 8), compare_step_3))

    compare_step_1 = And(Implies(z3.UGT(extract_8_bytes(rdi_add_temp, 16), extract_8_bytes(q, 16)), sq_end),
                         Implies(z3.ULT(extract_8_bytes(rdi_add_temp, 16), extract_8_bytes(q, 16)), direct_end),
                         Implies(extract_8_bytes(rdi_add_temp, 16) == extract_8_bytes(q, 16), compare_step_2))

    compare_step_0 = And(Implies(z3.UGT(extract_8_bytes(rdi_add_temp, 24), extract_8_bytes(q, 24)), sq_end),
                         Implies(z3.ULT(extract_8_bytes(rdi_add_temp, 24), extract_8_bytes(q, 24)), direct_end),
                         Implies(extract_8_bytes(rdi_add_temp, 24) == extract_8_bytes(q, 24), compare_step_1))

    start_compare = And(Implies(add_cf[3] == 1, sq_end),
                        Implies(add_cf[3] == 0, compare_step_0))

    s.add(add_steps)
    s.add(start_compare)


    target = And(Implies(z3.ULT(rsi + rdx, q), rdi == rsi + rdx),
                 Implies(z3.UGE(rsi + rdx, q), rdi == rsi + rdx - q))


    s.add(Not(target))

    res = s.check()

    print("Fr_rawAddLS correctness:", "OK (unsat)" if res == unsat else "FAILED (sat counterexample)")


if __name__ == '__main__':
    Verify_Fr_rawAddLS()
