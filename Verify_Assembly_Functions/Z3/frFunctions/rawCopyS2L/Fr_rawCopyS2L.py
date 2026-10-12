import time
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))
from asmCommands.tools import *


def Verify_Fr_rawCopyS2L():
    """
    Verify the correctness of Fr_rawCopyS2L assembly function
    Assembly semantics: Copy short (64-bit) to long (320-bit) format
    """

    s = Solver()


    rsi = BitVec('rsi', byte2bit(8))
    rdi = BitVec('rdi', byte2bit(40))
    rax0 = BitVec('rax0', byte2bit(8))


    s.add(extract_8_bits(rax0, 0) == 0x80)
    rax1 = BitVec('rax1', byte2bit(8))

    s.add(rax1 == rax0 << 56)

    s.add(extract_8_bytes(rdi, 0) == rax1)

    pos_condition = rsi >= 0

    pos = extract_8_bytes(rdi, 8) == rsi

    rax2 = BitVec('rax2', byte2bit(8))
    pos = And(pos, rax2 == rax1 ^ rax1)


    pos = And(pos,
              extract_8_bytes(rdi, 16) == rax2,
              extract_8_bytes(rdi, 24) == rax2,
              extract_8_bytes(rdi, 32) == rax2)

    s.add(Implies(pos_condition, pos))


    neg_condition = rsi < 0
    rsi0 = BitVec('rsi0', byte2bit(8) + 1)
    neg = And(extract_8_bytes(rsi0, 0) == rsi,
              Extract(64, 64, rsi0) == 0)


    rsi1 = BitVec('rsi1', byte2bit(8) + 1)
    neg = And(neg, rsi1 == rsi0 + 0x43e1f593f0000001)

    neg = And(neg, extract_8_bytes(rdi, 8) == extract_8_bytes(rsi1, 0))


    rsi2 = BitVec('rsi2', byte2bit(8) + 1)
    neg = And(neg,
              extract_8_bytes(rsi2, 0) == -1,
              Extract(64, 64, rsi2) == 0)

    rax3 = BitVec('rax3', byte2bit(8) + 1)
    neg = And(neg,
              extract_8_bytes(rax3, 0) == extract_8_bytes(rsi2, 0),
              Extract(64, 64, rax3) == 0)

    rax4 = BitVec('rax4', byte2bit(8) + 1)
    neg = And(neg, rax4 == rax3 + 0x2833e84879b97091 + LShR(rsi1, 64))

    neg = And(neg, extract_8_bytes(rdi, 16) == extract_8_bytes(rax4, 0))


    rax5 = BitVec('rax5', byte2bit(8) + 1)
    neg = And(neg,
              extract_8_bytes(rax5, 0) == extract_8_bytes(rsi2, 0),
              Extract(64, 64, rax5) == 0)

    rax6 = BitVec('rax6', byte2bit(8) + 1)
    neg = And(neg, rax6 == rax5 + 0xb85045b68181585d + LShR(rax4, 64))

    neg = And(neg, extract_8_bytes(rdi, 24) == extract_8_bytes(rax6, 0))


    rax7 = BitVec('rax7', byte2bit(8) + 1)
    neg = And(neg,
              extract_8_bytes(rax7, 0) == extract_8_bytes(rsi2, 0),
              Extract(64, 64, rax5) == 0)

    rax8 = BitVec('rax8', byte2bit(8) + 1)
    neg = And(neg, rax8 == rax7 + 0x30644e72e131a029 + LShR(rax6, 64))

    neg = And(neg, extract_8_bytes(rdi, 32) == extract_8_bytes(rax8, 0))

    s.add(Implies(neg_condition, neg))

    pos_target = And(extract_8_bytes(rdi, 0) == 0x8000000000000000,
                     extract_8_bytes(rdi, 8) == rsi)

    neg_target = And(extract_8_bytes(rdi, 0) == 0x8000000000000000,
                     rsi == extract_8_bytes(extract_n_bytes(rdi, 8,
                                                            32) - 0x30644e72e131a029b85045b68181585d2833e84879b9709143e1f593f0000001,
                                            0))
    target = And(Implies(pos_condition, pos_target), Implies(neg_condition, neg_target))

    s.add(Not(target))

    res = s.check()

    return res


if __name__ == '__main__':
    start_time = time.time()
    result = Verify_Fr_rawCopyS2L()
    end_time = time.time()

    print(f"\n=== Verifying Fr_rawCopyS2L ===", flush=True)
    print(f"Fr_rawCopyS2L: {'✓ UNSAT' if result == unsat else f'✗ {result}'}", flush=True)
    print(f'Total run time = {end_time - start_time}s')
