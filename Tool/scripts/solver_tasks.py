"""Run each equivalence task in a child process using the shared model."""
import json
import multiprocessing
import os
import signal
import time
import traceback
from pathlib import Path

CHECK_SECONDS = 1800

def atomic_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(data, indent=2) + "\n")
    os.replace(temporary, path)

def check_child(manager, stage: str, base: Path, modeling_s: float, compile_s: float) -> None:
    os.setsid()
    directory = base / stage
    directory.mkdir(parents=True, exist_ok=True)
    result = {
        "case_id": base.name,
        "stage": stage,
        "status": "RUNNING",
        "phase": "checking",
        "shared_model": True,
        "modeling_s": modeling_s,
        "compile_s": compile_s,
        "verification_limit_s": CHECK_SECONDS,
    }
    atomic_json(directory / "progress.json", result)
    started = time.monotonic()
    result["checking_started_monotonic"] = started
    atomic_json(directory / "progress.json", result)
    try:
        from Tools.Errors import SolverTimeoutError, SolverUnknownError, WitnessComputationError

        value = manager.check_constraint_equality() if stage == "constraint" else manager.check_compute_equality()
        result.update(value=value, status="VERIFIED" if value is True else "NOT_EQUIVALENT" if value is False else str(value))
    except WitnessComputationError as error:
        result.update(status="NOT_EQUIVALENT", value=False, failure_kind=error.failure_kind, diagnostic=str(error))
    except SolverTimeoutError as error:
        result.update(status="TIMEOUT", diagnostic=str(error))
    except SolverUnknownError as error:
        result.update(status="UNKNOWN", diagnostic=str(error))
    except Exception as error:
        result.update(status="ERROR", diagnostic=f"{type(error).__name__}: {error}", traceback=traceback.format_exc())
    finally:
        result["checking_s"] = time.monotonic() - started
        result["metrics"] = manager.metrics
        result["constraint_checks"] = manager.constraint_checks
        result["component_checks"] = manager.component_checks
        atomic_json(directory / "result.json", result)

def run_check(manager, stage: str, base: Path, modeling_s: float, compile_s: float) -> dict:
    directory = base / stage
    result_file = directory / "result.json"
    if result_file.exists():
        return json.loads(result_file.read_text())
    context = multiprocessing.get_context("fork")
    process = context.Process(target=check_child, args=(manager, stage, base, modeling_s, compile_s))
    process.start()
    progress_file = directory / "progress.json"
    check_started = None
    while process.is_alive():
        if progress_file.exists():
            try:
                progress = json.loads(progress_file.read_text())
                check_started = progress.get("checking_started_monotonic", check_started)
            except (OSError, json.JSONDecodeError):
                pass
        if check_started is not None and time.monotonic() - check_started >= CHECK_SECONDS:
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            process.join()
            result = {
                "case_id": base.name, "stage": stage, "status": "TIMEOUT", "phase": "checking",
                "shared_model": True, "modeling_s": modeling_s, "compile_s": compile_s,
                "checking_s": CHECK_SECONDS, "verification_limit_s": CHECK_SECONDS,
                "diagnostic": "External per-check wall-clock limit",
                "metrics": manager.metrics,
            }
            atomic_json(result_file, result)
            return result
        process.join(0.2)
    process.join()
    if result_file.exists():
        return json.loads(result_file.read_text())
    result = {
        "case_id": base.name, "stage": stage, "status": "PROCESS_ERROR", "phase": "checking",
        "shared_model": True, "modeling_s": modeling_s, "compile_s": compile_s,
        "diagnostic": f"Check process exited with code {process.exitcode}", "metrics": manager.metrics,
    }
    atomic_json(result_file, result)
    return result

