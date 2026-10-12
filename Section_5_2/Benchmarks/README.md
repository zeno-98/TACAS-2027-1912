# Benchmark Sources

The programs come from the [Picus benchmark repository](https://github.com/chyanju/picus-benchmarks/tree/d68b74b8cf752a4bb42f33d3950509a851754980) at commit `d68b74b8cf752a4bb42f33d3950509a851754980`.

## Contents

- **`cases/`**: program entries and project-local sources.
- **`libs/`**: shared circuit libraries.
- **`manifest.csv`**: the 458 experiment entries, their identifiers and paths, compiler settings, support status, and source checksums. Other source files provide include dependencies.
- **`Unsupported_cases.xlsx`**: the 30 unsupported cases, with manifest IDs, source paths relative to the repository root, and reasons (27 input-dependent loop counts and 3 input-dependent array indices). Rows follow manifest order; all columns support filtering.
- **`LICENSE`**: the Picus repository license. Original file-level notices are retained.

## Source Preparation

- Include paths are adjusted to the distributed directory layout without changing circuit logic. No main declaration is added during packaging.
- `original_sha256` identifies the experimental input; `sha256` identifies the distributed source after include-path reorganization and comment cleanup.
- Different parameter instantiations have their own entries. Unsupported entries remain available for inspection and are skipped by the runner.
