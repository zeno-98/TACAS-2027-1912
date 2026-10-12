# Reported Incorrect Compilations

This directory contains the issue analysis, cases, and experimental results for Section 5.1 and Table 4.

## Contents

- **`Analysis_of_GitHub_Issues.xlsx`**: the case-by-case analysis of 180 Circom GitHub issues.

  - **`Issue analysis` sheet**: classification and discussion for each report. The final column marks the ten reports considered in Section 5.1.
  - **`Category summary` sheet**: report counts for each category, totaling 180 issues.

- **`Cases/`**: the seven triggering programs, named by issue number: #393, #288, #283, #270, #245, #209, and #374.
- **`manifest.csv`**: case identifiers, source paths and checksums, and buggy/patched compiler versions for all fourteen instances.
- **`Results.xlsx`**: recorded results for the fourteen compilation instances, including status, compilation/modeling/checking times, and peak memory.
- **`run.py`**: the resource-limited experiment entry point.

## Case Selection

Most of the 180 reports concern documentation, tool usage, or understanding of syntax and semantics. Ten reports concern witness-calculator computation-equivalence violations:

- **#45 and #230**: the reported failures could not be reproduced from the supplied information.
- **#298**: uses BLS12-381, which CirTV currently does not support.
- **The remaining seven reports**: evaluated using buggy and patched compiler pairs.

## Experiment Settings

- **Compiler settings**: the versions listed in `manifest.csv`, all under O0 and the default BN128 prime.
- **Verification task**: computation equivalence.
- **Solving limit**: 1,800 seconds per instance, excluding compilation and model construction. No separate modeling time limit is imposed.
- **Memory limit**: 16,000,000,000 bytes of physical memory from AST/model construction through verification.

Installation and runner requirements are described in [Tool/README.md](../Tool/README.md).

## Run the Experiment

From the repository root, with the Python environment activated, run all fourteen instances:

```bash
python Section_5_1/run.py --output /tmp/cirtv-known-issues
```

For a single instance, add `--case <case ID>`, for example:

```bash
python Section_5_1/run.py --case issue209_buggy_2.1.6 --output /tmp/cirtv-issue209
```

Case IDs are listed in `manifest.csv`. New measurements are written separately from the recorded results.

## Recorded Results

- **`NOT_EQUIVALENT`**: the computation-equivalence check detects a violation.
- **`MODELING_DETECTED_ERROR`**: target modeling identifies invalid witness computation. #209 accesses an out-of-bounds witness location; #374 reads an unassigned signal. No solver check is needed for these modeling-detected errors.
- **`VERIFIED`**: the patched instance satisfies computation equivalence.

Table 4 reports modeling plus computation-checking time, excluding compilation, in milliseconds rounded to one decimal place. `Results.xlsx` records times in seconds and displays four decimal places.
