import argparse
import logging
import resource
import sys

from Model.Config import VerificationConfig, compare_versions
from Model.Main.CircuitManager import CircuitManager
from Model.Main.Runner import run_case
from Tools.ColorPrint import COLOR, colorPrint


def format_time_metric(value):
    return (
        value
        if not isinstance(value, str) or value == "N/A" or value == "SKIPPED"
        else f"{value} s"
    )


def format_perf_data_tsv_row(perf_data):
    headers = list(CircuitManager.get_perf_key_order())
    extra_headers = [k for k in perf_data.keys() if k not in headers]
    headers.extend(extra_headers)
    return "\t".join(str(perf_data.get(col, "")) for col in headers)


def color_print_equivalence(label, value):
    color = COLOR.DEFAULT
    if value is True:
        color = COLOR.GREEN
    elif value is False:
        color = COLOR.RED
    colorPrint(f"{label} : {value}", color)


def resolve_polish(version, polish_arg):
    if polish_arg is not None:
        return polish_arg
    if compare_versions(version, "2.2.0") >= 0:
        return "O1"
    return "O0"


def read_args():
    parser = argparse.ArgumentParser(
        prog="CirTV",
        add_help=False,
        formatter_class=argparse.RawTextHelpFormatter,
        description="Check constraint and computation equivalence for Circom compilation.",
        epilog="Default optimization: O1 for Circom >= 2.2.0; O0 for earlier versions.",
    )
    parser.add_argument(
        "-h", "-help", "--help", action="help", help="Show this help message and exit"
    )
    parser.add_argument(
        "circom_file_path", help="Circom source with a main component"
    )
    parser.add_argument("-v", "--version", default="2.2.3", help="Circom version (default: 2.2.3)")
    optimize_group = parser.add_mutually_exclusive_group()
    optimize_group.add_argument(
        "-O0", dest="polish", action="store_const", const="O0", help="Compiler optimization option O0"
    )
    optimize_group.add_argument(
        "-O1", dest="polish", action="store_const", const="O1", help="Compiler optimization option O1"
    )
    optimize_group.add_argument(
        "-O2", dest="polish", action="store_const", const="O2", help="Compiler optimization option O2"
    )
    parser.add_argument(
        "--NC", action="store_true", help="Disable computation equivalence checking"
    )
    parser.add_argument("--NR", action="store_true", help="Disable constraint equivalence checking")

    parser.add_argument(
        "--solver-timeout-ms",
        type=int,
        default=0,
        help="Per-query SMT time limit, 0 means unlimited",
    )
    parser.add_argument(
        "--process-timeout",
        type=float,
        default=None,
        help="Time limit in seconds per compiler/AST subprocess",
    )
    parser.add_argument(
        "--memory-mb", type=int, default=None, help="Process address-space limit in MiB (Linux)"
    )
    args = parser.parse_args()
    if (
        args.solver_timeout_ms < 0
        or (args.process_timeout is not None and args.process_timeout <= 0)
        or (args.memory_mb is not None and args.memory_mb <= 0)
    ):
        parser.error("Resource limits must be positive (solver timeout may be zero)")
    return args


def main():
    args = read_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    if args.memory_mb is not None:
        bound = args.memory_mb * 1024 * 1024
        _, hard = resource.getrlimit(resource.RLIMIT_AS)
        if hard != resource.RLIM_INFINITY:
            bound = min(bound, hard)
        resource.setrlimit(resource.RLIMIT_AS, (bound, hard))
    config = VerificationConfig(
        compiler_version=args.version,
        optimization_level=resolve_polish(args.version, args.polish),
        check_constraint=not args.NR,
        check_computation=not args.NC,
        computation_mode="component",
        constraint_mode="hybrid",
        produce_models=False,
        solver_timeout_ms=args.solver_timeout_ms,
        process_timeout_seconds=args.process_timeout,
    )
    manager = run_case(args.circom_file_path, config=config)
    for label in ("Constraint", "Computation"):
        color_print_equivalence(f"{label} Equivalence", manager.perf_data[f"{label} Equivalence"])
        print(
            f"{label} Equivalence Checking Time: {format_time_metric(manager.perf_data[f'{label} Equality Checking Time'])}"
        )
    status = manager.perf_data["Verification Status"]
    print(f"Verification Status: {status}")
    if manager.result.diagnostic:
        print(f"Diagnostic: {manager.result.diagnostic}")
    if config.print_tsv_row:
        print(format_perf_data_tsv_row(manager.perf_data))
    if config.write_csv:
        CircuitManager.append_perf_data_to_csv(config.result_csv_path, manager.perf_data)
    return (
        0 if status == "VERIFIED" else 1 if status in ("NOT_EQUIVALENT", "ARTIFACT_MISMATCH") else 2
    )


if __name__ == "__main__":
    sys.exit(main())
