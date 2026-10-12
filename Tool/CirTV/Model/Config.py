"""Configuration and compiler-version helpers for one verification run."""

from dataclasses import dataclass, replace


def compare_versions(left: str, right: str) -> int:
    a, b = tuple(map(int, left.split("."))), tuple(map(int, right.split(".")))
    size = max(len(a), len(b))
    a, b = a + (0,) * (size - len(a)), b + (0,) * (size - len(b))
    return (a > b) - (a < b)


@dataclass(frozen=True)
class VerificationConfig:
    compiler_version: str = "2.2.3"
    optimization_level: str = "O1"
    prime_name: str = "bn128"
    max_loop_depth: int = 1000
    solver_timeout_ms: int = 0
    process_timeout_seconds: float | None = None
    record_cpp_json: bool = False
    table_output: bool = True
    write_csv: bool = False
    result_csv_path: str = "./temp_file/result.csv"
    print_tsv_row: bool = False
    record_signal_classification: bool = False
    check_computation: bool = True
    computation_mode: str = "component"
    check_constraint: bool = True
    constraint_mode: str = "hybrid"
    skip_only_smt: bool = False
    assert_operator_properties: bool = False
    produce_models: bool = False
    binary_input: bool = False
    allow_undefined_branches: bool = False
    require_assignment_consistency: bool = True

    def __post_init__(self):
        if self.constraint_mode not in ("smt", "hybrid"):
            raise ValueError("constraint_mode must be smt or hybrid")
        if self.computation_mode not in ("whole", "component"):
            raise ValueError("computation_mode must be 'whole' or 'component'")

    def with_compiler(self, version: str, optimization_level: str, prime_name: str):
        return replace(
            self,
            compiler_version=version,
            optimization_level=optimization_level,
            prime_name=prime_name,
        )

    def old_version(self) -> bool:
        return compare_versions(self.compiler_version, "2.2.0") < 0

    def substitutions_enabled(self) -> bool:
        return (
            self.optimization_level in ("O1", "O2")
            and compare_versions(self.compiler_version, "2.1.8") >= 0
        )
