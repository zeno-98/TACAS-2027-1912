"""Run one direct-SMT baseline and mark the start of its solver check.

This marker lets the experiment controller exclude formula construction from
the ten-minute verification limit without changing the baseline formulas.
"""

import argparse
import importlib
import json
import os
import sys
import time
from pathlib import Path


ROOT = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("backend", choices=("Baseline_Z3", "Baseline_CVC5"))
    parser.add_argument("case")
    parser.add_argument("marker", type=Path)
    args = parser.parse_args()

    sys.path.insert(0, str(ROOT / args.backend))
    from Basis.FrFunctionsBV import Solver

    original_check = Solver.check

    def marked_check(self, *check_args, **check_kwargs):
        if not args.marker.exists():
            temporary = args.marker.with_suffix(".tmp")
            temporary.write_text(json.dumps({"started_monotonic": time.monotonic()}))
            os.replace(temporary, args.marker)
        result = original_check(self, *check_args, **check_kwargs)
        finished = args.marker.with_name("solver_finished.json")
        temporary = finished.with_suffix(".tmp")
        temporary.write_text(json.dumps({"finished_monotonic": time.monotonic()}))
        os.replace(temporary, finished)
        return result

    Solver.check = marked_check
    module = importlib.import_module("main")
    if args.case not in module.CASES:
        parser.error(f"unknown case: {args.case}")
    module.CASES[args.case]().computation_Check()


if __name__ == "__main__":
    main()
