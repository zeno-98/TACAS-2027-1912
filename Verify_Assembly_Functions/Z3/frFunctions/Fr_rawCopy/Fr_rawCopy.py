import time
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))
from asmCommands.tools import *


def Verify_Fr_rawCopy():
    """
    Verify the correctness of Fr_rawCopy assembly function
    Assembly semantics: Copy 32 bytes from source to destination
    Target property: After copy, destination should equal source
    """

    s = Solver()


    rsi = BitVec('rsi', byte2bit(32))
    rdi = BitVec('rdi', byte2bit(32))
    rax = [BitVec(f'rax_{i}', REGISTER_SIZE) for i in range(4)]


    s.add(rax[0] == extract_8_bytes(rsi, 0))

    s.add(extract_8_bytes(rdi, 0) == rax[0])


    s.add(rax[1] == extract_8_bytes(rsi, 8))

    s.add(extract_8_bytes(rdi, 8) == rax[1])


    s.add(rax[2] == extract_8_bytes(rsi, 16))

    s.add(extract_8_bytes(rdi, 16) == rax[2])


    s.add(rax[3] == extract_8_bytes(rsi, 24))

    s.add(extract_8_bytes(rdi, 24) == rax[3])


    target = rdi == rsi

    s.add(Not(target))

    res = s.check()

    return res


if __name__ == '__main__':
    start_time = time.time()
    result = Verify_Fr_rawCopy()
    end_time = time.time()

    print(f"\n=== Verifying Fr_rawCopy ===", flush=True)
    print(f"Fr_rawCopy: {'✓ UNSAT' if result == unsat else f'✗ {result}'}", flush=True)
    print(f'Total run time = {end_time - start_time}s')
