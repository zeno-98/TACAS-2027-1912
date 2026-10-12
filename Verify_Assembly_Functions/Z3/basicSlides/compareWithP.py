from asmCommands.ASMCommands import *

def comp_to_p_semantics(rdi):
    r0, r1, r2, r3 = rdi
    p0, p1, p2, p3 = split256(p256)

    rax = r3
    res, CF_3, OF, ZF_3, SF = CMP64(rax, p3)

    rax = r2
    res, CF_2, OF, ZF_2, SF = CMP64(rax, p2)

    rax = r1
    res, CF_1, OF, ZF_1, SF = CMP64(rax, p1)

    rax = r0
    res, CF_0, OF, ZF_0, SF = CMP64(rax, p0)

    jc = Or(
        CF_3,
        And(ZF_3, CF_2),
        And(ZF_3, ZF_2, CF_1),
        And(ZF_3, ZF_2, ZF_1, CF_0),
    )

    return jc


def verify_comp_to_p():
    s = Solver()
    r0, r1, r2, r3 = BitVecs('r0 r1 r2 r3', 64)
    jc = comp_to_p_semantics((r0, r1, r2, r3))

    rdi = mk256(r0, r1, r2, r3)

    lt = ULT(rdi, p256)


    spec = (jc == lt)

    s.add(Not(spec))
    res = s.check()
    print("comp_to_p correctness:", "OK (unsat)" if res == unsat else "FAILED (sat counterexample)")


if __name__ == '__main__':
    verify_comp_to_p()
