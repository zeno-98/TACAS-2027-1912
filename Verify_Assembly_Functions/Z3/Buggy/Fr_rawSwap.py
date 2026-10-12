import time
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from asmCommands.tools import *

def Verify_Fr_rawSwap():

    s = Solver()


    rsi = BitVec('rsi', byte2bit(32))
    rdi = BitVec('rdi', byte2bit(32))
    rsi_new = BitVec('rsi_new', byte2bit(32))
    rdi_new = BitVec('rdi_new', byte2bit(32))
    rax = [BitVec(f'rax_{i}', REGISTER_SIZE) for i in range(4)]
    rbx = [BitVec(f'rbx_{i}', REGISTER_SIZE) for i in range(4)]
    rcx = [BitVec(f'rcx_{i}', REGISTER_SIZE) for i in range(4)]


    s.add(rax[0] == extract_8_bytes(rsi, 0))

    s.add(rcx[0] == extract_8_bytes(rdi, 0))

    s.add(extract_8_bytes(rdi_new, 0) == rax[0])

    s.add(extract_8_bytes(rsi_new, 0) == rbx[0])


    s.add(rax[1] == extract_8_bytes(rsi, 8))

    s.add(rcx[1] == extract_8_bytes(rdi, 8))

    s.add(extract_8_bytes(rdi_new, 8) == rax[1])

    s.add(extract_8_bytes(rsi_new, 8) == rbx[1])


    s.add(rax[2] == extract_8_bytes(rsi, 16))

    s.add(rcx[2] == extract_8_bytes(rdi, 16))

    s.add(extract_8_bytes(rdi_new, 16) == rax[2])

    s.add(extract_8_bytes(rsi_new, 16) == rbx[2])


    s.add(rax[3] == extract_8_bytes(rsi, 24))

    s.add(rcx[3] == extract_8_bytes(rdi, 24))

    s.add(extract_8_bytes(rdi_new, 24) == rax[3])

    s.add(extract_8_bytes(rsi_new, 24) == rbx[3])


    target = And(rsi == rdi_new, rsi_new == rdi)

    s.add(Not(target))

    res = s.check()

    print("Fr_rawSwap correctness:", "OK (unsat)" if res == unsat else "FAILED (sat counterexample)")


if __name__ == '__main__':
    start_time = time.time()
    Verify_Fr_rawSwap()
    end_time = time.time()
    print(f'Total run time = {end_time - start_time}s')
