# Efficiency of Compositional Verification

This directory contains the cases, baseline models, and experimental results for Appendix A and Table 6.

## Contents

- **`Cases/`**: the twelve Circomlib instances used in the comparison: AND, OR, NOT, XOR, IsZero, IsEqual, MultiAND(4), LessThan(4), GreaterThan(4), Bits2Num(4), Mux1, and Switcher.
- **`manifest.csv`**: case identifiers, source paths, compiler settings, and source checksums.
- **`Baseline_Z3/`** and **`Baseline_CVC5/`**: manually constructed direct SMT models.

  - **`Basis/`**: shared modeling utilities and assembly-operation models.
  - **`Cases/`**: the twelve case models.
  - **`main.py`**: the direct baseline entry point.

- **`Results/`**: the recorded measurements and combined comparison.

  - **`Results.xlsx`**: the side-by-side results for CirTV, Z3, and CVC5, with one row per case. The second sheet describes the measurement settings.

- **Run scripts**:

  - **`run.py`**: the resource-limited CirTV experiment.
  - **`run_baseline_z3.py`** and **`run_baseline_cvc5.py`**: separate resource-limited baseline experiments.
  - **`run_baselines.py`** and **`timed_baseline.py`**: shared baseline execution and timing helpers.

## Experiment Settings

- **Compiler**: Circom 2.2.3, O1, and the default BN128 prime.
- **Solving limit**: 600 seconds per computation-equivalence check, excluding model/formula construction.
- **Memory limit**: 16,000,000,000 bytes of physical memory, covering construction and solving for each approach.
- **Baseline encoding**: source computation in integer logic and witness-calculator computation, including assembly routines, in bit-vector logic. Solver-supported conversions connect the domains.

Installation and runner requirements are described in [Tool/README.md](../Tool/README.md).

## Run the Experiments

From the repository root, with the Python environment activated:

- **CirTV**: run all twelve cases.

  ```bash
  python Appendix_A/run.py --output /tmp/cirtv-efficiency
  ```

- **Z3 baseline**: run all twelve cases with Z3.

  ```bash
  python Appendix_A/run_baseline_z3.py --output /tmp/cirtv-baseline-z3
  ```

- **CVC5 baseline**: run all twelve cases with CVC5.

  ```bash
  python Appendix_A/run_baseline_cvc5.py --output /tmp/cirtv-baseline-cvc5
  ```

For a single instance, add `--case AND` to the CirTV command or `--only-case AND` to either baseline command. New measurements are written separately from the recorded results.

## Recorded Results

`Results/Results.xlsx` records each method's status, construction/checking times in seconds, and peak memory in decimal GB. Timing cells display four decimal places while retaining the underlying precision. Table 6 presents CirTV checking times in milliseconds with one decimal place.

CirTV verifies all twelve instances. Z3 reaches the memory limit on nine and times out on three; CVC5 times out on all twelve. OOT denotes timeout and OOM denotes out of memory.
