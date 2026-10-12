import time
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))
from asmCommands.ASMCommands import *
from basicSlides.compareWithP import verify_comp_to_p
from basicSlides.subq import varify_raw_sq


def add_with_carry_semantics(rsi, rdx):
    """
    Semantics of addition with carry
    """
    s0, s1, s2, s3 = rsi
    d0, d1, d2, d3 = rdx

    rax = s0
    res, CF, OF, ZF, SF = ADD64(rax, d0)
    r0 = res

    rax = s1
    res, CF, OF, ZF, SF = ADC64(rax, d1, CF)
    r1 = res

    rax = s2
    res, CF, OF, ZF, SF = ADC64(rax, d2, CF)
    r2 = res

    rax = s3
    res, CF, OF, ZF, SF = ADC64(rax, d3, CF)
    r3 = res

    return r0, r1, r2, r3, CF


def verify_add_with_carry():
    """
    Verify addition with carry correctness and overflow
    """
    s = Solver()

    s0, s1, s2, s3 = BitVecs('s0 s1 s2 s3', 64)
    d0, d1, d2, d3 = BitVecs('d0 d1 d2 d3', 64)

    r0, r1, r2, r3, CF = add_with_carry_semantics((s0, s1, s2, s3), (d0, d1, d2, d3))

    rsi = mk256(s0, s1, s2, s3)
    rdx = mk256(d0, d1, d2, d3)
    rdi = mk256(r0, r1, r2, r3)

    s.add(ULT(rsi, p256))
    s.add(ULT(rdx, p256))

    results = []

    s.push()
    s.add(rdi != (rsi + rdx))
    res1 = s.check()
    results.append(res1)
    s.pop()

    s.push()
    s.add(CF)
    res2 = s.check()
    results.append(res2)
    s.pop()

    return all(r == unsat for r in results)


def Fr_rawAdd_semantics(rsi, rdx):
    """
    Semantics of Fr_rawAdd: (rsi + rdx) % p
    """
    rdi_0 = rsi + rdx
    lt = ULT(rdi_0, p256)
    return If(lt, rdi_0, (rdi_0 - p256))


def verify_Fr_rawAdd():
    """
    Verify Fr_rawAdd correctness
    """
    s = Solver()
    s0, s1, s2, s3 = BitVecs('s0 s1 s2 s3', 64)
    d0, d1, d2, d3 = BitVecs('d0 d1 d2 d3', 64)
    rsi = mk256(s0, s1, s2, s3)
    rdx = mk256(d0, d1, d2, d3)

    rdi = Fr_rawAdd_semantics(rsi, rdx)

    s.add(ULT(rsi, p256))
    s.add(ULT(rdx, p256))

    spec = rdi == (rsi + rdx) % p256

    s.add(Not(spec))

    res = s.check()
    return res


def comprehensive_Fr_rawAdd_verification():
    """
    Comprehensive verification of Fr_rawAdd
    """
    results = []

    results.append(verify_add_with_carry())

    varify_raw_sq()
    verify_comp_to_p()
    results.append(verify_Fr_rawAdd() == unsat)

    all_passed = all(results)
    return all_passed


if __name__ == '__main__':
    start_time = time.time()
    all_passed = comprehensive_Fr_rawAdd_verification()
    end_time = time.time()

    print(f"\n=== Verifying Fr_rawAdd ===", flush=True)
    print(f"Fr_rawAdd: {'✓ UNSAT' if all_passed else '✗ FAILED'}", flush=True)
    print(f'Total run time = {end_time - start_time}s')

