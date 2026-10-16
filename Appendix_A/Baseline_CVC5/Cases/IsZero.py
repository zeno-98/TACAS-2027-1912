if __package__ in (None, ""):
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from Basis.FrFunctionsBV import *
from Basis.CaseTools import _ComputationOnlyCase, _field_range, _iszero_target, _report


class IsZero(_ComputationOnlyCase):
    def computation_Check(self):
        solver = Solver()
        value = Int("in")
        source_out = Int("out")
        field_input = FrElement("F_in")
        solver.add(_field_range(value), _field_range(source_out))
        solver.add(field_input.equals_int_constraint(value))
        solver.add(source_out == If(value == 0, 1, 0))
        target_out = _iszero_target(solver, "isz", value)
        solver.add(Not(target_out.equals_int_constraint(source_out)))
        return _report(solver)

if __name__ == "__main__":
    IsZero().computation_Check()
