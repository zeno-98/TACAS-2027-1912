# Recorded Results

Each of `O0/`, `O1/`, and `O2/` contains 458 records with matching case IDs.

## Contents

- **`results.csv`**: recorded measurements and statuses, preserving numerical precision.
- **`Results.xlsx`**: the same records in spreadsheet form, with timing cells displayed to four decimal places.
- **`oom_events.json`**: elapsed stage times of recorded out-of-memory events, used for the paper's figure markers.

## Result Fields

- **`compile_s`**: compilation time in seconds.
- **`modeling_s`**: AST/model construction time in seconds.
- **`constraint_checking_s`** and **`computation_checking_s`**: solving time for each verification task, excluding modeling.
- **Status fields**: distinguish successful stages, timeouts, memory limits, and stages not run.
- **`memory_peak_bytes`**: recorded physical-memory peak, where available.
- **Diagnostics**: explain unsupported cases and resource failures.

## Success Statuses and Rates

- **Modeling success**: `model_status == MODELED`.
- **Verification success**: the corresponding stage status is `VERIFIED`.
- **Overall success**: modeling and both checks succeed.
- **Success rates**: use 458 as the denominator, including the 30 unsupported programs.
