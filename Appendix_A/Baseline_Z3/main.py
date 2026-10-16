import argparse

from Cases.AND import AND
from Cases.NOT import NOT
from Cases.OR import OR
from Cases.XOR import XOR
from Cases.IsZero import IsZero
from Cases.IsEqual import IsEqual
from Cases.LessThan4 import LessThan4
from Cases.GreaterThan4 import GreaterThan4
from Cases.Bits2Num4 import Bits2Num4
from Cases.Mux1 import Mux1
from Cases.Switcher import Switcher
from Cases.MultiAND4 import MultiAND4


CASES = {
    cls.__name__: cls
    for cls in (
        AND, OR, NOT, XOR, MultiAND4,
        IsZero, IsEqual, LessThan4, GreaterThan4, Bits2Num4, Mux1, Switcher,
    )
}


def main():
    parser = argparse.ArgumentParser(description="Run an Appendix A direct-SMT baseline")
    parser.add_argument("case", choices=CASES, nargs="?", default="AND")
    parser.add_argument(
        "--include-constraint", action="store_true",
        help="also run the legacy constraint check (the paper reports computation only)",
    )
    args = parser.parse_args()
    case = CASES[args.case]()
    if args.include_constraint:
        case.constraint_Check()
    case.computation_Check()


if __name__ == "__main__":
    main()
