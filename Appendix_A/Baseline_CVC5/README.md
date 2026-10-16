# Baseline CVC5

`Basis/` models finite-field assembly operations using bit-vectors and connects them with source-level integer computation. `Cases/` contains the twelve manually constructed cases, with one Python file per case.

Run from this directory with `python main.py AND` to inspect a single computation-equivalence query. This direct entry does not enforce the paper's resource limits. Use `python Appendix_A/run_baseline_cvc5.py --only-case AND` from the repository root for the resource-limited experiment.
