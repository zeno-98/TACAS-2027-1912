if __package__ in (None, ""):
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from Basis.FrFunctionsBV import *
from Basis.CaseTools import P, _ComputationOnlyCase, _field_range, _iszero_target, _report


class IsEqual(_ComputationOnlyCase):
    def computation_Check(self):
        solver = Solver()
        left, right, source_out = Ints("left right out")
        f_left, f_right = FrElement("F_left"), FrElement("F_right")
        solver.add(_field_range(left), _field_range(right), _field_range(source_out))
        solver.add(f_left.equals_int_constraint(left), f_right.equals_int_constraint(right))
        solver.add(source_out == If(left == right, 1, 0))


        difference = Int("difference")
        f_difference = FrElement("F_difference")
        solver.add(_field_range(difference), difference == (right - left) % P)
        solver.add(fr_sub_constraint(f_difference, f_right, f_left))
        solver.add(f_difference.equals_int_constraint(difference))
        target_out = _iszero_target(solver, "iseq_isz", difference)
        solver.add(Not(target_out.equals_int_constraint(source_out)))
        return _report(solver)

if __name__ == "__main__":
    IsEqual().computation_Check()
