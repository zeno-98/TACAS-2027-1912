if __package__ in (None, ""):
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from Basis.FrFunctionsBV import *
from Basis.CaseTools import P, _ComputationOnlyCase, _field_range, _report


class Mux1(_ComputationOnlyCase):
    def computation_Check(self):
        solver = Solver()
        c0, c1, selector, source_out = Ints("c0 c1 selector out")
        f_c0, f_c1, f_selector = (
            FrElement("F_c0"), FrElement("F_c1"), FrElement("F_selector")
        )
        for value, field_value in ((c0, f_c0), (c1, f_c1), (selector, f_selector)):
            solver.add(_field_range(value), field_value.equals_int_constraint(value))
        solver.add(_field_range(source_out))
        solver.add(source_out == ((c1 - c0) * selector + c0) % P)

        difference = FrElement("F_mux_difference")
        selected_delta = FrElement("F_mux_selected_delta")
        target_expr = FrElement("F_mux_target_expr")
        target_out = FrElement("F_mux_out")
        solver.add(fr_sub_constraint(difference, f_c1, f_c0))
        solver.add(fr_mul_constraint(selected_delta, difference, f_selector))
        solver.add(fr_add_constraint(target_expr, selected_delta, f_c0))
        solver.add(fr_copy_constraint(target_out, target_expr))
        solver.add(Not(target_out.equals_int_constraint(source_out)))
        return _report(solver)

if __name__ == "__main__":
    Mux1().computation_Check()
