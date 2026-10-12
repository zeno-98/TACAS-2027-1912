from asmCommands.ASMCommands import *

def raw_sq_semantics(r):
    r0, r1, r2, r3 = r
    q0, q1, q2, q3 = split256(p256)

    rax = q0
    res, CF, OF, ZF, SF = SUB64(r0, rax)
    r0 = res

    rax = q1
    res, CF, OF, ZF, SF = SBB64(r1, rax, CF)
    r1 = res

    rax = q2
    res, CF, OF, ZF, SF = SBB64(r2, rax, CF)
    r2 = res

    rax = q3
    res, CF, OF, ZF, SF = SBB64(r3, rax, CF)
    r3 = res

    return r0, r1, r2, r3


def varify_raw_sq():
    s = Solver()

    r0, r1, r2, r3 = BitVecs('r0 r1 r2 r3', 64)

    r0_, r1_, r2_, r3_ = raw_sq_semantics((r0, r1, r2, r3))

    rdi = mk256(r0, r1, r2, r3)
    rdi_ = mk256(r0_, r1_, r2_, r3_)

    s.add(rdi_ != (rdi - p256))

    res = s.check()
    print("raw sub q correctness:", "OK (unsat)" if res == unsat else "FAILED (sat counterexample)")


if __name__ == '__main__':
    varify_raw_sq()
