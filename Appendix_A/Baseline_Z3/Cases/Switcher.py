if __package__ in (None, ""):
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from Basis.FrFunctionsBV import *
from Basis.CaseTools import P, _ComputationOnlyCase, _field_range, _report


class Switcher(_ComputationOnlyCase):
    def computation_Check(self):
        solver = Solver()
        selector, left, right, source_left, source_right = Ints(
            "selector left right out_left out_right"
        )
        f_selector, f_left, f_right = (
            FrElement("F_selector"), FrElement("F_left"), FrElement("F_right")
        )
        for value, field_value in (
            (selector, f_selector), (left, f_left), (right, f_right)
        ):
            solver.add(_field_range(value), field_value.equals_int_constraint(value))
        solver.add(_field_range(source_left), _field_range(source_right))

        aux = Int("switcher_aux")
        neg_aux = Int("switcher_neg_aux")
        solver.add(_field_range(aux), _field_range(neg_aux))
        solver.add(aux == ((right - left) * selector) % P)
        solver.add(neg_aux == (-aux) % P)
        solver.add(source_left == (aux + left) % P)
        solver.add(source_right == (neg_aux + right) % P)

        difference = FrElement("F_switcher_difference")
        f_aux = FrElement("F_switcher_aux")
        f_neg_aux = FrElement("F_switcher_neg_aux")
        left_expr = FrElement("F_switcher_left_expr")
        right_expr = FrElement("F_switcher_right_expr")
        target_left = FrElement("F_switcher_out_left")
        target_right = FrElement("F_switcher_out_right")
        solver.add(fr_sub_constraint(difference, f_right, f_left))
        solver.add(fr_mul_constraint(f_aux, difference, f_selector))
        solver.add(f_aux.equals_int_constraint(aux))

        solver.add(f_neg_aux.equals_int_constraint(neg_aux))
        solver.add(fr_add_constraint(left_expr, f_aux, f_left))
        solver.add(fr_add_constraint(right_expr, f_neg_aux, f_right))
        solver.add(fr_copy_constraint(target_left, left_expr))
        solver.add(fr_copy_constraint(target_right, right_expr))
        solver.add(
            Or(
                Not(target_left.equals_int_constraint(source_left)),
                Not(target_right.equals_int_constraint(source_right)),
            )
        )
        return _report(solver)

if __name__ == "__main__":
    Switcher().computation_Check()
