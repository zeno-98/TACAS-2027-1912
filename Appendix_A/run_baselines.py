"""Serial, memory-limited TACAS direct-SMT baseline experiment.

Formula construction is untimed. The ten-minute clock starts at Solver.check.
Each entire construction/check process is capped at 16 GB physical memory.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path


ROOT = Path(__file__).resolve().parent
CASES = (
    "AND", "OR", "NOT", "XOR", "MultiAND4", "IsZero", "IsEqual",
    "LessThan4", "GreaterThan4", "Bits2Num4", "Mux1", "Switcher",
)
BACKENDS = ("Baseline_Z3", "Baseline_CVC5")
MEMORY_BYTES = 16_000_000_000
CHECK_SECONDS = 600


def write_json(path: Path, data: dict):
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n")
    os.replace(temporary, path)


def memory_stats() -> dict:
    relative = Path("/proc/self/cgroup").read_text().strip().split(":")[-1].lstrip("/")
    directory = Path("/sys/fs/cgroup") / relative
    return {
        "memory_limit_bytes": (directory / "memory.max").read_text().strip(),
        "memory_peak_bytes": int((directory / "memory.peak").read_text().strip()),
        "memory_events": (directory / "memory.events").read_text().strip(),
    }


def run_worker(backend: str, case: str, base: Path):
    base.mkdir(parents=True, exist_ok=True)
    marker = base / "solver_started.json"
    if marker.exists():
        marker.unlink()
    finished_marker = base / "solver_finished.json"
    if finished_marker.exists():
        finished_marker.unlink()
    started = time.monotonic()
    timed_out = False
    with (base / "solver.log").open("w") as log:
        command = [sys.executable, "-u", str(ROOT / "timed_baseline.py"), backend, case, str(marker)]
        process = subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
        solver_started = None
        while process.poll() is None:
            if solver_started is None and marker.exists():
                try:
                    solver_started = json.loads(marker.read_text())["started_monotonic"]
                except (OSError, json.JSONDecodeError, KeyError):
                    pass
            if solver_started is not None and time.monotonic() - solver_started >= CHECK_SECONDS:
                os.killpg(process.pid, signal.SIGKILL)
                timed_out = True
                break
            time.sleep(0.2)
        process.wait()

    ended = time.monotonic()
    output = (base / "solver.log").read_text(errors="replace")
    if solver_started is None and marker.exists():
        solver_started = json.loads(marker.read_text()).get("started_monotonic")
    solver_finished = (json.loads(finished_marker.read_text()).get("finished_monotonic")
                       if finished_marker.exists() else None)
    memory = memory_stats()
    events = dict(line.split() for line in memory["memory_events"].splitlines())
    if int(events.get("oom_kill", 0)) > 0:
        status = "MEMORY_LIMIT"
    elif timed_out:
        status = "TIMEOUT"
    elif process.returncode != 0:
        status = "ERROR"
    elif "PASS (UNSAT)" in output:
        status = "VERIFIED"
    elif "FAIL (SAT)" in output:
        status = "NOT_EQUIVALENT"
    elif "UNKNOWN" in output:
        status = "UNKNOWN"
    else:
        status = "ERROR"
    result = {
        "backend": backend.removeprefix("Baseline_"),
        "case": case,
        "status": status,
        "construction_s": None if solver_started is None else solver_started - started,
        "checking_s": CHECK_SECONDS if timed_out else (
            solver_finished - solver_started if solver_finished is not None and solver_started is not None
            else None if solver_started is None else ended - solver_started),
        "wall_s": ended - started,
        "timeout_s": CHECK_SECONDS,
        "return_code": process.returncode,
        "memory": memory,
    }
    write_json(base / "result.json", result)


def write_csv(output: Path):
    rows = []
    for backend in BACKENDS:
        for case in CASES:
            path = output / backend / case / "result.json"
            if path.exists():
                item = json.loads(path.read_text())
                rows.append({
                    "backend": item["backend"], "case": case, "status": item["status"],
                    "construction_s": item["construction_s"], "checking_s": item["checking_s"],
                    "wall_s": item["wall_s"], "timeout_s": item["timeout_s"],
                    "memory_peak_bytes": item["memory"]["memory_peak_bytes"],
                    "memory_limit_bytes": item["memory"]["memory_limit_bytes"],
                })
    fields = ("backend", "case", "status", "construction_s", "checking_s", "wall_s",
              "timeout_s", "memory_peak_bytes", "memory_limit_bytes")
    with (output / "results.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            writer.writerow({key: f"{value:.4f}" if isinstance(value, float) else value
                             for key, value in row.items()})


def main(backend_default=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=ROOT / "rerun_baselines")
    parser.add_argument("--worker", nargs=2, metavar=("BACKEND", "CASE"))
    parser.add_argument("--only-case", choices=CASES)
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    if args.worker:
        backend, case = args.worker
        run_worker(backend, case, output / backend / case)
        return
    for backend in (backend_default,) if backend_default else BACKENDS:
        for case in CASES:
            if args.only_case and case != args.only_case:
                continue
            base = output / backend / case
            if (base / "result.json").exists():
                continue
            command = ["systemd-run", "--user", "--scope", "-p", f"MemoryMax={MEMORY_BYTES}",
                       "-p", "MemoryAccounting=yes", sys.executable, str(Path(__file__).resolve()),
                       "--output", str(output), "--worker", backend, case]
            completed = subprocess.run(command, capture_output=True, text=True)
            if not (base / "result.json").exists():
                base.mkdir(parents=True, exist_ok=True)
                write_json(base / "launch_error.json", {
                    "return_code": completed.returncode, "stdout": completed.stdout,
                    "stderr": completed.stderr,
                })
            write_csv(output)
            result_file = base / "result.json"
            status = json.loads(result_file.read_text())["status"] if result_file.exists() else "LAUNCH_ERROR"
            print(f"{backend} {case}: {status}", flush=True)


if __name__ == "__main__":
    main()
