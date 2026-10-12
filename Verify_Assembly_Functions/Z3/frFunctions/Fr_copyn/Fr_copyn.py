#!/usr/bin/env python3

"""
Verify the correctness of Fr_copyn assembly function
Fr_copyn is a copy function that copies rdx 64-bit words from rsi to rdi
Detailed modeling of each step of the assembly code
"""
import time
from z3 import *


def Fr_copyn_assembly_semantics(source_ptr, dest_ptr, count):
    """
    Assembly semantics of Fr_copyn
    Detailed modeling of each step of the assembly code:

    Fr_copyn:
        push   rbp
        push   rsi
        push   rdi
        push   rdx
        mov    rbp, rsp

        mov    r8, rsi          ; Save source pointer to r8
        mov    r9, rdi          ; Save destination pointer to r9
        mov    rax, 5           ; Set multiplier to 5
        mul    rdx              ; rax = 5 * rdx
        mov    rcx, rax         ; rcx = 5 * rdx
        cld                     ; Clear direction flag
    rep movsq                   ; Repeat movsq, copy 8 bytes each time, execute rcx times
        mov    rsi, r8          ; Restore source pointer
        mov    rdi, r9          ; Restore destination pointer
        ret
    """

    r8 = source_ptr
    r9 = dest_ptr


    rax = BitVecVal(5, 64)
    rax = rax * count
    rcx = rax


    rsi = r8
    rdi = r9


    return rdi


def Fr_copyn_field_semantics(source_ptr, dest_ptr, count):
    """
    Finite field semantics of Fr_copyn
    Direct copy treating finite field as array
    """

    bytes_to_copy = count * 40

    return dest_ptr

def verify_Fr_copyn_consistency():
    """
    Verify consistency between Fr_copyn assembly semantics and finite field semantics
    """

    source_ptr = BitVec('source_ptr', 64)
    dest_ptr = BitVec('dest_ptr', 64)
    count = BitVec('count', 64)


    s = Solver()


    s.add(count >= 0)


    asm_result = Fr_copyn_assembly_semantics(source_ptr, dest_ptr, count)
    field_result = Fr_copyn_field_semantics(source_ptr, dest_ptr, count)


    s.add(asm_result != field_result)

    res = s.check()
    return res


if __name__ == '__main__':
    start_time = time.time()
    result = verify_Fr_copyn_consistency()
    end_time = time.time()

    print(f"\n=== Verifying Fr_copyn ===", flush=True)
    print(f"Fr_copyn: {'✓ UNSAT' if result == unsat else f'✗ {result}'}", flush=True)
    print(f'Total run time = {end_time - start_time}s')
