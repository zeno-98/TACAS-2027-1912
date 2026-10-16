if __package__ in (None, ""):
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from Basis.FrFunctionsBV import *
from Basis.CaseTools import _ComputationOnlyCase, _constant, _field_range, _report


class GreaterThan4(_ComputationOnlyCase):
    swap_inputs = True

    def computation_Check(self):
        solver = Solver()
        left, right, source_out = Ints("left right out")
        f_left, f_right = FrElement("F_left"), FrElement("F_right")
        solver.add(left >= 0, left < 16, right >= 0, right < 16)
        solver.add(_field_range(source_out))
        solver.add(f_left.equals_int_constraint(left), f_right.equals_int_constraint(right))

        first, second = (right, left) if self.swap_inputs else (left, right)
        f_first, f_second = (f_right, f_left) if self.swap_inputs else (f_left, f_right)
        solver.add(source_out == If(first < second, 1, 0))


        added = FrElement("F_cmp_added")
        encoded_f = FrElement("F_cmp_encoded")
        encoded = Int("cmp_encoded")
        solver.add(encoded == first + 16 - second, encoded >= 0, encoded < 32)
        solver.add(fr_add_constraint(added, f_first, _constant(16)))
        solver.add(fr_sub_constraint(encoded_f, added, f_second))
        solver.add(encoded_f.equals_int_constraint(encoded))

        bits = []
        for index in range(5):
            bit = Int(f"cmp_bit_{index}")
            f_bit = FrElement(f"F_cmp_bit_{index}")
            solver.add(bit == (encoded / (1 << index)) % 2)
            solver.add(f_bit.equals_int_constraint(bit))
            bits.append((bit, f_bit))
        solver.add(encoded == Sum([bit * (1 << i) for i, (bit, _) in enumerate(bits)]))

        target_expr = FrElement("F_cmp_target_expr")
        target_out = FrElement("F_cmp_target_out")
        solver.add(fr_sub_constraint(target_expr, _constant(1), bits[4][1]))
        solver.add(fr_copy_constraint(target_out, target_expr))
        solver.add(Not(target_out.equals_int_constraint(source_out)))
        return _report(solver)

if __name__ == "__main__":
    GreaterThan4().computation_Check()
