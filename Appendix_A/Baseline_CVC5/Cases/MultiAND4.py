if __package__ in (None, ""):
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from Basis.FrFunctionsBV import *
from Basis.CaseTools import P, _ComputationOnlyCase, _field_range, _report


class MultiAND4(_ComputationOnlyCase):
    def computation_Check(self):
        solver = Solver()
        values = [Int(f"in_{index}") for index in range(4)]
        field_values = [FrElement(f"F_in_{index}") for index in range(4)]
        source_out = Int("out")
        for value, field_value in zip(values, field_values):
            solver.add(_field_range(value), field_value.equals_int_constraint(value))
        solver.add(_field_range(source_out))
        solver.add(source_out == (values[0] * values[1] * values[2] * values[3]) % P)


        left_product = FrElement("F_multiand_left")
        right_product = FrElement("F_multiand_right")
        target_expr = FrElement("F_multiand_target_expr")
        target_out = FrElement("F_multiand_out")
        solver.add(fr_mul_constraint(left_product, field_values[0], field_values[1]))
        solver.add(fr_mul_constraint(right_product, field_values[2], field_values[3]))
        solver.add(fr_mul_constraint(target_expr, left_product, right_product))
        solver.add(fr_copy_constraint(target_out, target_expr))
        solver.add(Not(target_out.equals_int_constraint(source_out)))
        return _report(solver)

if __name__ == "__main__":
    MultiAND4().computation_Check()
