"""Compile, build one model, and run the requested equivalence checks."""
import argparse
import csv
import hashlib
import json
import os
import re
import signal
import subprocess
import sys
import time
import traceback
import uuid
from pathlib import Path

import solver_tasks

TOOL = Path(__file__).resolve().parents[1]
ROOT = TOOL.parent
CIRTV = TOOL / "CirTV"
MEMORY_BYTES = 16_000_000_000
RESULT_FIELDS = (
    "case_id", "case", "issue", "variant", "compiler", "optimization", "outcome",
    "compile_status", "model_status", "compile_s", "modeling_s",
    "constraint_status", "constraint_checking_s", "computation_status",
    "computation_checking_s", "memory_peak_bytes", "memory_limit_bytes", "oom_kill",
    "source_path", "skip_reason", "diagnostic", "signals", "signal_count_method",
)
sys.path.insert(0, str(CIRTV))


def read(path):
    return json.loads(path.read_text()) if path.exists() else {}


def manager_for(case, directory):
    from Model.Config import VerificationConfig
    from Model.Main.CircuitManager import CircuitManager
    from Tools.ExpandedCVC5 import ExpandedCVC5
    config = VerificationConfig(
        compiler_version=case["compiler"], optimization_level=case["optimization"],
        prime_name="bn128", max_loop_depth=100000,
        check_constraint="constraint" in case["checks"], check_computation=True,
        constraint_mode="hybrid", computation_mode="component",
        solver_timeout_ms=solver_tasks.CHECK_SECONDS * 1000,
        process_timeout_seconds=None, table_output=False, produce_models=False,
    )
    CircuitManager.set_temp_file_dir(str(directory / "artifacts"))
    CircuitManager.set_ast_builder_path(str(CIRTV / "dependence/AstBuilder"))
    CircuitManager.set_compiler_path(str(CIRTV / "dependence/circom"))
    manager = CircuitManager(str(ROOT / case["path"]), ExpandedCVC5("bn128", config=config))
    manager.metrics.update(read(directory / "compile.json").get("metrics", {}))
    return manager


def compile_case(case, directory):
    from Model.Config import compare_versions
    source = ROOT / case["path"]
    if hashlib.sha256(source.read_bytes()).hexdigest() != case["sha256"]:
        raise ValueError(f"Source checksum mismatch: {case['path']}")
    artifacts = directory / "artifacts" / source.stem
    artifacts.mkdir(parents=True, exist_ok=True)
    command = [str(CIRTV / "dependence" / ("circom" + case["compiler"])), str(source),
               "--prime", "bn128", "--r1cs", "--sym", "--c", "--json", "-o", str(artifacts),
               "--" + case["optimization"]]
    if compare_versions(case["compiler"], "2.1.8") >= 0:
        command.append("--simplification_substitution")
    started = time.monotonic()
    completed = subprocess.run(command, capture_output=True, text=True)
    (directory / "compiler_stdout.log").write_text(completed.stdout)
    (directory / "compiler_stderr.log").write_text(completed.stderr)
    match = re.search(r"template instances:\s*(\d+)", completed.stdout, re.IGNORECASE)
    instances = int(match.group(1)) if match else "N/A"
    labels = re.search(r"labels:\s*(\d+)", completed.stdout, re.IGNORECASE)
    result = {"status": "COMPILED" if completed.returncode == 0 else "COMPILE_ERROR",
              "compile_s": time.monotonic() - started,
              "signals": int(labels.group(1)) - 1 if labels else case.get("signals", ""),
              "signal_count_method": "compiler_labels" if labels else case.get("signal_count_method", ""),
              "metrics": {"template instances": instances,
                          "Compile Passed": completed.returncode == 0}}
    solver_tasks.atomic_json(directory / "compile.json", result)
    return completed.returncode == 0


def memory_directory():
    for line in Path("/proc/self/cgroup").read_text().splitlines():
        if line.startswith("0::"):
            return Path("/sys/fs/cgroup") / line[3:].lstrip("/")
    raise RuntimeError("cgroup v2 is required for physical-memory accounting")


def worker(case, directory):
    from Tools.Errors import WitnessComputationError
    cgroup = memory_directory()
    started = time.monotonic()
    solver_tasks.atomic_json(directory / "progress.json", {
        "phase": "modeling", "started_monotonic": started, "cgroup": str(cgroup)})
    try:
        manager = manager_for(case, directory)
        manager.pick_information()
        modeling_s = time.monotonic() - started
        solver_tasks.atomic_json(directory / "model.json", {
            "status": "MODELED", "modeling_s": modeling_s, "metrics": manager.metrics})
        for stage in case["checks"]:
            solver_tasks.atomic_json(directory / "progress.json", {
                "phase": stage, "started_monotonic": time.monotonic(), "cgroup": str(cgroup)})
            solver_tasks.run_check(manager, stage, directory, modeling_s,
                                   read(directory / "compile.json")["compile_s"])
    except WitnessComputationError as error:
        solver_tasks.atomic_json(directory / "model.json", {
            "status": "MODELING_DETECTED_ERROR", "modeling_s": time.monotonic() - started,
            "diagnostic": str(error), "failure_kind": error.failure_kind})
    except Exception as error:
        solver_tasks.atomic_json(directory / "model.json", {
            "status": "MODEL_ERROR", "modeling_s": time.monotonic() - started,
            "diagnostic": str(error), "traceback": traceback.format_exc()})
    finally:
        if (cgroup / "memory.peak").exists():
            solver_tasks.atomic_json(directory / "memory.json", {
                "memory_peak_bytes": int((cgroup / "memory.peak").read_text()),
                "memory_events": (cgroup / "memory.events").read_text()})


def run_case(case, directory, modeling_limit):
    directory.mkdir(parents=True, exist_ok=True)
    solver_tasks.atomic_json(directory / "case.json", case)
    if not compile_case(case, directory):
        return
    unit = "cirtv-" + uuid.uuid4().hex
    command = ["systemd-run", "--user", "--scope", "--unit", unit,
               "-p", f"MemoryMax={MEMORY_BYTES}", "-p", "MemoryAccounting=yes",
               sys.executable, str(Path(__file__).resolve()), "--worker", str(directory),
               "--check-seconds", str(solver_tasks.CHECK_SECONDS)]
    timed_out = False
    peak = 0
    events = {}
    with (directory / "run.log").open("w") as log:
        process = subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT)
        while process.poll() is None:
            progress = read(directory / "progress.json")
            if progress.get("cgroup"):
                cgroup = Path(progress["cgroup"])
                try:
                    peak = max(peak, int((cgroup / "memory.peak").read_text()))
                    events = dict(line.split() for line in (cgroup / "memory.events").read_text().splitlines())
                except OSError:
                    pass
            if (modeling_limit is not None and progress.get("phase") == "modeling"
                    and time.monotonic() - progress["started_monotonic"] >= modeling_limit):
                subprocess.run(["systemctl", "--user", "kill", "--signal=SIGKILL", unit + ".scope"],
                               capture_output=True)
                timed_out = True
                break
            time.sleep(0.1)
        process.wait()
    memory = read(directory / "memory.json")
    peak = max(peak, memory.get("memory_peak_bytes", 0))
    if memory.get("memory_events"):
        events = dict(line.split() for line in memory["memory_events"].splitlines())
    status = subprocess.run(["systemctl", "--user", "show", unit + ".scope", "--property=Result"],
                            capture_output=True, text=True).stdout.strip()
    oom = int(events.get("oom_kill", 0)) > 0 or "oom-kill" in status
    model = read(directory / "model.json")
    progress = read(directory / "progress.json")
    if timed_out:
        solver_tasks.atomic_json(directory / "model.json", {"status": "TIMEOUT", "modeling_s": modeling_limit})
    elif not model:
        solver_tasks.atomic_json(directory / "model.json", {
            "status": "MEMORY_LIMIT" if oom else "PROCESS_ERROR",
            "diagnostic": "See run.log for the subprocess result"})
    for phase in case["checks"]:
        result_file = directory / phase / "result.json"
        result = read(result_file)
        if result.get("status") == "PROCESS_ERROR" or (
                not result and progress.get("phase") == phase and model):
            stage_progress = read(directory / phase / "progress.json")
            started = stage_progress.get("checking_started_monotonic",
                                         progress.get("started_monotonic", time.monotonic()))
            solver_tasks.atomic_json(result_file, {
                "status": "MEMORY_LIMIT" if oom else "PROCESS_ERROR",
                "checking_s": time.monotonic() - started})
    solver_tasks.atomic_json(directory / "memory.json", {
        "memory_peak_bytes": peak, "memory_limit_bytes": MEMORY_BYTES,
        "oom_kill": int(oom), "events": events})


def normalize_record(record):
    row = {key: record.get(key, "") for key in RESULT_FIELDS}
    row["case"] = record.get("case") or record.get("display_name") or record["case_id"]
    row["source_path"] = record.get("source_path") or record.get("path", "")
    for stage in ("constraint", "computation"):
        key = stage + "_checking_s"
        if row[key] in ("", None):
            row[key] = record.get(stage + "_s", "")
    return row


def outcome(case, model, results, compilation, memory):
    if case.get("supported") == "no":
        return "SKIPPED_" + (case.get("skip_reason") or "UNSUPPORTED")
    statuses = [model.get("status", "NOT_RUN")] + [
        results[stage].get("status", "NOT_RUN") for stage in case["checks"]
    ]
    if statuses == ["MODELED"] + ["VERIFIED"] * len(case["checks"]):
        return "VERIFIED"
    timeout = "TIMEOUT" in statuses
    oom = int(memory.get("oom_kill", 0) or 0) > 0 or "MEMORY_LIMIT" in statuses
    if timeout and oom:
        return "TIMEOUT_AND_OOM"
    if oom:
        return "OOM"
    if timeout:
        return "TIMEOUT"
    if compilation.get("status") == "COMPILE_ERROR":
        return "COMPILE_ERROR"
    return next((status for status in statuses if status not in ("MODELED", "VERIFIED", "NOT_RUN")), "NOT_RUN")


def summarize(output):
    rows = []
    for file in sorted((output / "runs").glob("*/*/case.json")):
        d = file.parent
        case = read(file)
        model = read(d / "model.json")
        compilation = read(d / "compile.json")
        memory = read(d / "memory.json")
        row = {**case, "compile_status": compilation.get("status", "NOT_RUN"),
               "compile_s": compilation.get("compile_s", ""),
               "model_status": model.get("status", "NOT_RUN"), "modeling_s": model.get("modeling_s", "")}
        results = {}
        for stage in ("constraint", "computation"):
            result = read(d / stage / "result.json")
            results[stage] = result
            row[stage + "_status"] = result.get("status", "NOT_RUN")
            row[stage + "_checking_s"] = result.get("checking_s", "")
        row.update(memory)
        row["memory_limit_bytes"] = memory.get("memory_limit_bytes", MEMORY_BYTES)
        row["signals"] = compilation.get("signals", case.get("signals", ""))
        row["signal_count_method"] = compilation.get("signal_count_method", case.get("signal_count_method", ""))
        row["outcome"] = outcome(case, model, results, compilation, memory)
        row["diagnostic"] = " | ".join(dict.fromkeys(
            item["diagnostic"] for item in (model, results["constraint"], results["computation"])
            if item.get("diagnostic")
        ))
        rows.append(normalize_record(row))
    if rows:
        with (output / "results.csv").open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=RESULT_FIELDS, lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)


def main(manifest_default=None, seconds_default=1800, modeling_default=1800):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=manifest_default)
    parser.add_argument("--case", help="Case ID or display name; omit to run all supported cases")
    parser.add_argument("--optimizations", nargs="+", choices=("O0", "O1", "O2"))
    parser.add_argument("--output", type=Path)
    parser.add_argument("--check-seconds", type=int, default=seconds_default)
    parser.add_argument("--modeling-seconds", type=int, default=modeling_default)
    parser.add_argument("--worker", type=Path, help=argparse.SUPPRESS)
    args = parser.parse_args()
    solver_tasks.CHECK_SECONDS = args.check_seconds
    if args.worker:
        directory = args.worker.resolve()
        worker(read(directory / "case.json"), directory)
        return
    if args.check_seconds <= 0 or (args.modeling_seconds is not None and args.modeling_seconds <= 0):
        parser.error("Time limits must be positive")
    if args.manifest is None:
        parser.error("--manifest is required")
    session = subprocess.run(["systemctl", "--user", "show-environment"],
                             capture_output=True, text=True)
    if session.returncode:
        parser.error("A working user systemd session is required: " + session.stderr.strip())
    output = (args.output or args.manifest.parent / "rerun_results").resolve()
    output.mkdir(parents=True, exist_ok=True)
    rows = list(csv.DictReader(args.manifest.open()))
    selected = [r for r in rows if args.case is None or args.case in (r['case_id'],r.get('case'))]
    if not selected:
        parser.error("No matching case")
    for row in selected:
        for opt in args.optimizations or [row.get('optimization', 'O1')]:
            case = dict(row, optimization=opt, id=row['case_id'],
                        checks=row.get('checks', 'constraint,computation').split(','))
            directory = output / "runs" / opt / row['case_id']
            if (directory / "case.json").exists():
                parser.error(f"Output already contains this instance: {directory}; use a new output directory")
            if row.get("supported") == "no":
                directory.mkdir(parents=True, exist_ok=True)
                solver_tasks.atomic_json(directory / "case.json", case)
                summarize(output)
                print(row['case_id'] + ": unsupported input-dependent control flow or indexing", flush=True)
                continue
            run_case(case, directory, args.modeling_seconds)
            summarize(output)
            print(f"{row['case_id']} {opt}: {read(directory / 'model.json').get('status', 'COMPILE_ERROR')}", flush=True)


if __name__ == "__main__":
    main()
