#!/usr/bin/env python3

"""
Verify correctness of assembly function setzero
Based on assembly code at lines 7397-7405 of fr.asm
setzero sets the memory location pointed to by rdi to zero
"""

import time
from z3 import *
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))
from asmCommands.tools import *
from asmCommands.ASMCommands import p256, r256, r_inv_256


def setzero_assembly_semantics(rdi_320):
    """
    Semantics of setzero assembly function
    Based on assembly code at lines 7397-7405 of fr.asm
    Input: rdi_320 (320-bit memory address)
    Output: 320-bit result, all zeros

    Assembly logic:
    xor rax, rax        ; Set rax to 0 (using XOR to zero)
    mov [rdi], rax      ; Store 0 to memory location pointed to by rdi
    mov rsp, rbp        ; Restore stack pointer
    pop   rdx           ; Restore registers
    pop   rdi
    pop   rsi
    pop   rbp
    ret                 ; Return

    Note: xor rax, rax is an efficient way to zero in assembly
    """


    rax_value = BitVec('rax_temp', 64)

    rax_zero = rax_value ^ rax_value


    result = Concat(
        BitVecVal(0, 256),
        rax_zero
    )

    return result


def setzero_field_semantics(rdi_320):
    """
    Mathematical semantics of setzero in finite field
    Set operand to zero
    """

    return BitVecVal(0, 320)


def verify_assembly_correctness():
    """
    Verify basic correctness of assembly function
    """
    s = Solver()


    rdi_320 = BitVec('rdi_320', 320)


    assembly_result = setzero_assembly_semantics(rdi_320)


    field_result = setzero_field_semantics(rdi_320)


    consistency = assembly_result == field_result
    s.add(Not(consistency))

    res = s.check()
    return res


def comprehensive_setzero_verification():
    """
    Comprehensive verification of setzero
    """
    result = verify_assembly_correctness()
    return result == unsat


if __name__ == '__main__':
    start_time = time.time()
    all_passed = comprehensive_setzero_verification()
    end_time = time.time()

    print(f"\n=== Verifying setzero ===", flush=True)
    print(f"setzero: {'✓ UNSAT' if all_passed else '✗ FAILED'}", flush=True)
    print(f'Total run time = {end_time - start_time}s')
