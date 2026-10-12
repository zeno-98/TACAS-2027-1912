import time
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))
from asmCommands.tools import *


def Verify_Fr_rawSubLL():
    """
    Verify the correctness of Fr_rawSubLL assembly function
    Assembly semantics: Compute subtraction in finite field
    rdi = (rsi - rdx) mod p
    """
    s = Solver()

    rsi = BitVec('rsi', byte2bit(32))
    rdx = BitVec('rdx', byte2bit(32))
    rdi = BitVec('rdi', byte2bit(32))

    q = BitVec('q', byte2bit(32))
    s.add(q == 0x30644e72e131a029b85045b68181585d2833e84879b9709143e1f593f0000001)
    s.add(z3.UGT(q, rsi))
    s.add(z3.UGT(q, rdx))

    rdi_sub_temp = BitVec('rdi_sub_temp', byte2bit(32))

    sub_cf = [BitVec(f'sub_cf_{i}', REGISTER_SIZE + 1) for i in range(4)]
    sub_temp_O = [BitVec(f'sub_temp_O_{i}', REGISTER_SIZE + 1) for i in range(4)]
    sub_temp_A = [BitVec(f'sub_temp_A_{i}', REGISTER_SIZE + 1) for i in range(4)]
    sub_temp_B = [BitVec(f'sub_temp_B_{i}', REGISTER_SIZE + 1) for i in range(4)]

    sub_step0 = And(extract_8_bytes(sub_temp_A[0], 0) == extract_8_bytes(rsi, 0),
                    extract_highest_bit(sub_temp_A[0]) == 0,
                    extract_8_bytes(sub_temp_B[0], 0) == extract_8_bytes(rdx, 0),
                    extract_highest_bit(sub_temp_B[0]) == 0,
                    sub_temp_O[0] == sub_temp_A[0] - sub_temp_B[0],
                    sub_cf[0] == z3.LShR(sub_temp_O[0], 64),
                    extract_8_bytes(rdi_sub_temp, 0) == extract_8_bytes(sub_temp_O[0], 0))

    sub_step1 = And(extract_8_bytes(sub_temp_A[1], 0) == extract_8_bytes(rsi, 8),
                    extract_highest_bit(sub_temp_A[1]) == 0,
                    extract_8_bytes(sub_temp_B[1], 0) == extract_8_bytes(rdx, 8),
                    extract_highest_bit(sub_temp_B[1]) == 0,
                    sub_temp_O[1] == sub_temp_A[1] - sub_temp_B[1] - sub_cf[0],
                    sub_cf[1] == z3.LShR(sub_temp_O[1], 64),
                    extract_8_bytes(rdi_sub_temp, 8) == extract_8_bytes(sub_temp_O[1], 0))

    sub_step2 = And(extract_8_bytes(sub_temp_A[2], 0) == extract_8_bytes(rsi, 16),
                    extract_highest_bit(sub_temp_A[2]) == 0,
                    extract_8_bytes(sub_temp_B[2], 0) == extract_8_bytes(rdx, 16),
                    extract_highest_bit(sub_temp_B[2]) == 0,
                    sub_temp_O[2] == sub_temp_A[2] - sub_temp_B[2] - sub_cf[1],
                    sub_cf[2] == z3.LShR(sub_temp_O[2], 64),
                    extract_8_bytes(rdi_sub_temp, 16) == extract_8_bytes(sub_temp_O[2], 0))

    sub_step3 = And(extract_8_bytes(sub_temp_A[3], 0) == extract_8_bytes(rsi, 24),
                    extract_highest_bit(sub_temp_A[3]) == 0,
                    extract_8_bytes(sub_temp_B[3], 0) == extract_8_bytes(rdx, 24),
                    extract_highest_bit(sub_temp_B[3]) == 0,
                    sub_temp_O[3] == sub_temp_A[3] - sub_temp_B[3] - sub_cf[2],
                    sub_cf[3] == z3.LShR(sub_temp_O[3], 64),
                    extract_8_bytes(rdi_sub_temp, 24) == extract_8_bytes(sub_temp_O[3], 0))

    sub_steps = And(sub_step0, sub_step1, sub_step2, sub_step3)

    direct_end = rdi == rdi_sub_temp

    add_cf = [BitVec(f'add_cf_{i}', REGISTER_SIZE + 1) for i in range(4)]
    add_temp_O = [BitVec(f'add_temp_O_{i}', REGISTER_SIZE + 1) for i in range(4)]
    add_temp_A = [BitVec(f'add_temp_A_{i}', REGISTER_SIZE + 1) for i in range(4)]
    add_temp_B = [BitVec(f'add_temp_B_{i}', REGISTER_SIZE + 1) for i in range(4)]

    add_step0 = And(extract_8_bytes(add_temp_A[0], 0) == extract_8_bytes(rdi_sub_temp, 0),
                    extract_highest_bit(add_temp_A[0]) == 0,
                    extract_8_bytes(add_temp_B[0], 0) == extract_8_bytes(q, 0),
                    extract_highest_bit(add_temp_B[0]) == 0,
                    add_temp_O[0] == add_temp_A[0] + add_temp_B[0],
                    add_cf[0] == z3.LShR(add_temp_O[0], 64),
                    extract_8_bytes(rdi, 0) == extract_8_bytes(add_temp_O[0], 0))

    add_step1 = And(extract_8_bytes(add_temp_A[1], 0) == extract_8_bytes(rdi_sub_temp, 8),
                    extract_highest_bit(add_temp_A[1]) == 0,
                    extract_8_bytes(add_temp_B[1], 0) == extract_8_bytes(q, 8),
                    extract_highest_bit(add_temp_B[1]) == 0,
                    add_temp_O[1] == add_temp_A[1] + add_temp_B[1] + add_cf[0],
                    add_cf[1] == z3.LShR(add_temp_O[1], 64),
                    extract_8_bytes(rdi, 8) == extract_8_bytes(add_temp_O[1], 0))

    add_step2 = And(extract_8_bytes(add_temp_A[2], 0) == extract_8_bytes(rdi_sub_temp, 16),
                    extract_highest_bit(add_temp_A[2]) == 0,
                    extract_8_bytes(add_temp_B[2], 0) == extract_8_bytes(q, 16),
                    extract_highest_bit(add_temp_B[2]) == 0,
                    add_temp_O[2] == add_temp_A[2] + add_temp_B[2] + add_cf[1],
                    add_cf[2] == z3.LShR(add_temp_O[2], 64),
                    extract_8_bytes(rdi, 16) == extract_8_bytes(add_temp_O[2], 0))

    add_step3 = And(extract_8_bytes(add_temp_A[3], 0) == extract_8_bytes(rdi_sub_temp, 24),
                    extract_highest_bit(add_temp_A[3]) == 0,
                    extract_8_bytes(add_temp_B[3], 0) == extract_8_bytes(q, 24),
                    extract_highest_bit(add_temp_B[3]) == 0,
                    add_temp_O[3] == add_temp_A[3] + add_temp_B[3] + add_cf[2],
                    add_cf[3] == z3.LShR(add_temp_O[3], 64),
                    extract_8_bytes(rdi, 24) == extract_8_bytes(add_temp_O[3], 0))

    add_steps = And(add_step0, add_step1, add_step2, add_step3)

    s.add(sub_steps)
    s.add(And(Implies(sub_cf[3] == 0, direct_end),
              Implies(sub_cf[3] == 1, add_steps)))


    target = And(Implies(z3.UGE(rsi, rdx), rdi == rsi - rdx),
                 Implies(z3.ULT(rsi, rdx), rdi == rsi - rdx + q))


    s.add(Not(target))

    res = s.check()

    return res


if __name__ == '__main__':
    start_time = time.time()
    result = Verify_Fr_rawSubLL()
    end_time = time.time()

    print(f"\n=== Verifying Fr_rawSub ===", flush=True)
    print(f"Fr_rawSub: {'✓ UNSAT' if result == unsat else f'✗ {result}'}", flush=True)
    print(f'Total run time = {end_time - start_time}s')
