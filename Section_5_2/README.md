# Picus Benchmark Evaluation

This directory contains the benchmarks and experimental results for Section 5.2 and Appendix C. The 458 compilable Circom programs come from the [public Picus benchmarks](https://github.com/chyanju/picus-benchmarks/tree/d68b74b8cf752a4bb42f33d3950509a851754980), covering arithmetic circuits, hashing, signatures, voting, and identity applications.

## Contents

- **`Benchmarks/`**: the benchmark programs and their dependencies.

  - **`cases/`**: program entries and project-local sources.
  - **`libs/`**: shared circuit libraries.
  - **`Unsupported_cases.xlsx`**: the 30 unsupported cases and their reasons.
  - **`manifest.csv`**: identifiers, source paths, compiler settings, support status, and source checksums for the 458 cases.

- **`Results/`**: recorded experimental results.

  - **`O0/`**, **`O1/`**, and **`O2/`**: results under each compiler optimization option, with 458 matching case IDs in each set.
  - Each folder contains **`results.csv`**, **`Results.xlsx`**, and **`oom_events.json`**. See [Results/README.md](Results/README.md) for their contents and statistical definitions.

- **`run.py`**: the resource-limited experiment entry point.

Source organization and include-path adjustments are described in [Benchmarks/README.md](Benchmarks/README.md).

## Experiment Settings

- **Compiler**: Circom 2.2.3, under O0, O1, and O2, with the default BN128 prime.
- **Stages**: modeling (Steps 1–3 and 5), constraint-equivalence checking (Step 4), and computation-equivalence checking (Step 6).
- **Time limit**: 1,800 seconds for each stage. Compilation has no time limit; modeling is excluded from the checking times.
- **Memory limit**: 16,000,000,000 bytes of physical memory from AST/model construction through verification, excluding compilation.

Installation and runner requirements are described in [Tool/README.md](../Tool/README.md).

## Run the Experiment

From the repository root, with the Python environment activated, run all supported cases under all three optimization options:

```bash
python Section_5_2/run.py --optimizations O0 O1 O2 --output /path/to/new-results
```

To run only one optimization option, use `--optimizations O1`. For a single case, add `--case <case ID or name>`, for example:

```bash
python Section_5_2/run.py --case circomlib-cff5ab6/AND@gates --optimizations O1 --output /tmp/cirtv-and
```

Case IDs and names are listed in `Benchmarks/manifest.csv`. The runner skips known unsupported programs. New measurements are written separately from the recorded results.

## Recorded Results

- **Unsupported programs**: 27 have input-dependent loop counts and 3 have input-dependent array indices. All three stages of their compilation instances count as failed in the reported rates.
- **Other unsuccessful instances**: reach time or memory limits.
- **Overall success**: requires successful modeling and both equivalence checks. Rates use all 458 compilable programs as the denominator.

The detailed stage results and time statistics are described in [Results/README.md](Results/README.md).
