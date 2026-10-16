if __package__ in (None, ""):
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import time

from Basis.FrElement import *
from Basis.FrFunctionsBV import *
from Cases.Case import Case


class NOT(Case):
    def computation_Check(self):
        s = Solver()
        s.setOption("produce-models", "false")


        a = Int("a")
        out = Int("out")


        F_a = FrElement("F_a")
        F_out = FrElement("F_out")
        F_exp = [FrElement("F_exp_0"), FrElement("F_exp_1"), FrElement("F_exp_2")]


        C = [CircuitConstants(shortVal=0x01,
                              longVal=0x0e0a77c19a07df2f666ea36f7879462e36fc76959f60cd29ac96341c4ffffffb,
                              typeVal=FrElement.Fr_SHORTMONTGOMERY),
             CircuitConstants(shortVal=0x02,
                              longVal=0x1c14ef83340fbe5eccdd46def0f28c5c6df8ed2b3ec19a53592c68389ffffff6,
                              typeVal=FrElement.Fr_SHORTMONTGOMERY)]

        s.add(And(a >= 0, a < FrElement.P_int))
        s.add(And(out >= 0, out < FrElement.P_int))


        s.add(F_a.equals_int_constraint(a))


        s.add(out == (1 + a - 2 * a) % FrElement.P_int)


        s.add(fr_add_constraint(F_exp[1], C[0], F_a))
        s.add(fr_mul_constraint(F_exp[2], C[1], F_a))
        s.add(fr_sub_constraint(F_exp[0], F_exp[1], F_exp[2]))
        s.add(fr_copy_constraint(F_out, F_exp[0]))

        s.add(Not(F_out.equals_int_constraint(out)))

        start_time = time.time()

        res = s.check()

        end_time = time.time()
        TE_time = end_time - start_time
        print(f'Computation Equivalence Checking Time: {TE_time:.4f} s')

        if res == unsat:
            print("PASS (UNSAT)")
        else:
            print("FAIL (SAT): found counterexample model:")

    def constraint_Check(self):
        s = Solver()
        s.solver.setLogic("QF_NIA")
        s.setOption("produce-models", "false")

        a = Int("a")
        out = Int("out")

        s.add(And(a >= 0, a < FrElement.P_int))
        s.add(And(out >= 0, out < FrElement.P_int))

        a_ = Int("a_")
        out_ = Int("out_")

        s.add(And(a_ >= 0, a_ < FrElement.P_int))
        s.add(And(out_ >= 0, out_ < FrElement.P_int))

        m1 = 21888242871839275222246405745257275088548364400416034343698204186575808495616

        circom_constraint = out == ((1 + a) - (2 * a)) % FrElement.P_int
        R1CS_constraint = ((1 * 1) + (m1 * out_) + (m1 * a_)) % FrElement.P_int == 0
        ext = And(a == a_, out == out_)
        inv = ext


        s.push()
        s.add(ext)
        s.add(Not(Implies(circom_constraint, R1CS_constraint)))

        start_time = time.time()
        res = s.check()
        end_time = time.time()
        TE_time = end_time - start_time
        s.pop()

        print(f'Constraint Completeness Checking Time: {TE_time:.4f} s')

        if res == unsat:
            print("PASS (UNSAT)")
        else:
            print("FAIL (SAT): found counterexample model:")


        s.push()
        s.add(inv)
        s.add(Not(Implies(R1CS_constraint, circom_constraint)))

        start_time = time.time()
        res = s.check()
        end_time = time.time()
        TE_time = end_time - start_time
        s.pop()

        print(f'Constraint Soundness Checking Time: {TE_time:.4f} s')

        if res == unsat:
            print("PASS (UNSAT)")
        else:
            print("FAIL (SAT): found counterexample model:")


if __name__ == '__main__':
    case = NOT()
    case.computation_Check()
