"""Library orchestration; presentation and CLI configuration live in main.py."""

import resource
import subprocess

from Model.Config import VerificationConfig
from Model.Main.CircuitManager import CircuitManager
from Model.Main.Results import VerificationStatus
from Tools.Errors import (
    ArtifactMappingError,
    ResourceLimitError,
    SolverTimeoutError,
    SolverUnknownError,
    UnexpectedCPPWitnessParsingError,
    UnsupportedSyntaxError,
    WitnessComputationError,
)
from Tools.ExpandedCVC5 import ExpandedCVC5
from Tools.Logging import log_message


def run_case(main_path, version="2.2.3", prime_name="bn128", polish="O1", *, config=None):
    config = config or VerificationConfig(
        compiler_version=version, optimization_level=polish, prime_name=prime_name
    )
    version, polish, prime_name = (
        config.compiler_version,
        config.optimization_level,
        config.prime_name,
    )
    exp_slv = ExpandedCVC5(prime_name, config=config)

    modeling_time_data = list()
    manager = CircuitManager(main_path, exp_slv)
    manager.set_perf_data("Solver Timeout ms", config.solver_timeout_ms)
    manager.set_perf_data("Process Timeout s", config.process_timeout_seconds)
    stage = "compile"
    failed = False
    try:
        compile_pass = manager.compile_case(version, polish, prime_name)

        if compile_pass:
            stage = "modeling"
            manager.pick_information(modeling_time_data)

            log_message("-- CHECKING COMPILER CORRECTNESS --")
            if config.record_signal_classification:

                manager.check_signal_tag_equality()

            stage = "constraint"
            if config.check_constraint:
                constraint_equality = manager.check_constraint_equality()
            elif config.skip_only_smt:
                constraint_equality = manager.check_constraint_equality(skip_smt_solve=True)
            else:
                constraint_equality = "SKIPPED"
                manager.set_perf_data("Constraint Equality Checking Time", "SKIPPED")
                manager.set_perf_data("Constraint Equivalence", constraint_equality)
            manager.result.record_check(
                "constraint",
                constraint_equality,
                manager.metrics.get("Constraint Equality Checking Time"),
            )

            stage = "computation"
            if config.check_computation:
                computation_equality = manager.check_compute_equality()
            elif config.skip_only_smt:
                computation_equality = manager.check_compute_equality(skip_smt_solve=True)
            else:
                computation_equality = "SKIPPED"
                manager.set_perf_data("Computation Equality Checking Time", "SKIPPED")
                manager.set_perf_data("Computation Equivalence", computation_equality)
            manager.result.record_check(
                "computation",
                computation_equality,
                manager.metrics.get("Computation Equality Checking Time"),
            )

            manager.get_main_info()

        verdicts = [
            manager.perf_data.get(k) for k in ("Constraint Equivalence", "Computation Equivalence")
        ]
        status = (
            "COMPILE_ERROR"
            if not compile_pass
            else "NOT_EQUIVALENT"
            if any(v is False for v in verdicts)
            else "VERIFIED"
            if any(v is True for v in verdicts)
            and all(v is True or v == "SKIPPED" for v in verdicts)
            else "PARTIAL"
        )
        manager.set_perf_data("Verification Status", status)
    except (SolverTimeoutError, subprocess.TimeoutExpired) as e:
        failed = True
        manager.set_perf_data("Verification Status", "TIMEOUT")
        manager.set_perf_data("Diagnostic", str(e))
    except SolverUnknownError as e:
        failed = True
        manager.set_perf_data("Verification Status", "UNKNOWN")
        manager.set_perf_data("Diagnostic", str(e))
    except WitnessComputationError as e:
        failed = True
        manager.set_perf_data("Verification Status", "NOT_EQUIVALENT")
        manager.set_perf_data("Computation Equivalence", False)
        manager.set_perf_data("Computation Failure Kind", e.failure_kind)
        manager.set_perf_data("Diagnostic", str(e))
        manager.result.record_check("computation", False, None)
        manager.result.computation.diagnostic = str(e)
    except ArtifactMappingError as e:
        failed = True
        manager.set_perf_data("Verification Status", "ARTIFACT_MISMATCH")
        manager.set_perf_data("Diagnostic", str(e))
    except (UnsupportedSyntaxError, NotImplementedError) as e:
        failed = True
        manager.set_perf_data("Verification Status", "UNSUPPORTED")
        manager.set_perf_data("Diagnostic", str(e))
    except (ResourceLimitError, MemoryError) as e:
        failed = True
        manager.set_perf_data("Verification Status", "RESOURCE_LIMIT")
        manager.set_perf_data("Diagnostic", str(e))
    except UnexpectedCPPWitnessParsingError as e:
        failed = True
        manager.set_perf_data("Verification Status", "MODELING_ERROR")
        manager.set_perf_data("Modeling Failure Kind", "CPP_WITNESS_PARSING_ERROR")
        manager.set_perf_data("Diagnostic", str(e))
    except Exception as e:
        failed = True
        manager.set_perf_data("Verification Status", "MODELING_ERROR")
        manager.set_perf_data("Diagnostic", f"{type(e).__name__}: {e}")
    manager.set_perf_data("Peak Memory KiB", resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    manager.result.status = VerificationStatus(manager.perf_data["Verification Status"])
    manager.result.diagnostic = manager.perf_data.get("Diagnostic", "")
    if failed:
        manager.result.diagnostic = manager.result.diagnostic or manager.result.status.value
        manager.set_perf_data("Diagnostic", manager.result.diagnostic)
        manager.result.failed_stage = stage
        if stage in ("constraint", "computation"):
            check = getattr(manager.result, stage)
            check.status = manager.result.status
            check.diagnostic = manager.result.diagnostic
    return manager
