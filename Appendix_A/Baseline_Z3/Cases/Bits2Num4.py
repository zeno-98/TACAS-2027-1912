if __package__ in (None, ""):
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from Basis.FrFunctionsBV import *
from Basis.CaseTools import P, _ComputationOnlyCase, _constant, _field_range, _report


class Bits2Num4(_ComputationOnlyCase):
    def computation_Check(self):
        solver = Solver()
        values = [Int(f"in_{i}") for i in range(4)]
        field_values = [FrElement(f"F_in_{i}") for i in range(4)]
        source_out = Int("out")
        for value, field_value in zip(values, field_values):
            solver.add(_field_range(value), field_value.equals_int_constraint(value))
        solver.add(_field_range(source_out))
        solver.add(source_out == Sum([value * (1 << i) for i, value in enumerate(values)]) % P)

        accumulator = _constant(0)
        weight = _constant(1)
        for index, field_value in enumerate(field_values):
            product = FrElement(f"F_b2n_product_{index}")
            next_accumulator = FrElement(f"F_b2n_acc_{index}")
            next_weight = FrElement(f"F_b2n_weight_{index}")
            solver.add(fr_mul_constraint(product, field_value, weight))
            solver.add(fr_add_constraint(next_accumulator, accumulator, product))
            solver.add(fr_add_constraint(next_weight, weight, weight))
            accumulator, weight = next_accumulator, next_weight

        target_out = FrElement("F_b2n_out")
        solver.add(fr_copy_constraint(target_out, accumulator))
        solver.add(Not(target_out.equals_int_constraint(source_out)))
        return _report(solver)

if __name__ == "__main__":
    Bits2Num4().computation_Check()
