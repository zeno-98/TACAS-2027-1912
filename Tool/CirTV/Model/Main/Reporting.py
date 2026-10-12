import csv
from pathlib import Path


def append_perf_data_to_csv(csv_path, perf_data, deprecated_columns=frozenset({"Case Name"})):
    path = Path(csv_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    filtered_perf_data = {k: v for k, v in perf_data.items() if k not in deprecated_columns}

    headers = []
    rows = []
    if path.exists() and path.stat().st_size > 0:
        with path.open("r", newline="", encoding="utf-8") as f:
            rows = list(csv.reader(f))
            if rows:
                headers = [h for h in rows[0] if h not in deprecated_columns]
    should_rewrite_existing = bool(rows) and len(headers) != len(rows[0])

    if not headers:
        headers = list(filtered_perf_data.keys())
    else:
        missing_headers = [k for k in filtered_perf_data.keys() if k not in headers]
        if missing_headers or should_rewrite_existing:
            headers.extend(missing_headers)
            old_rows = rows[1:] if rows else []
            with path.open("w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(headers)
                for old_row in old_rows:
                    old_row_trimmed = [
                        value
                        for i, value in enumerate(old_row)
                        if i < len(rows[0]) and rows[0][i] not in deprecated_columns
                    ]
                    writer.writerow(old_row_trimmed + [""] * (len(headers) - len(old_row_trimmed)))

    row = [filtered_perf_data.get(col, "") for col in headers]

    write_header = (not path.exists()) or path.stat().st_size == 0
    with path.open("a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if write_header:
            writer.writerow(headers)
        writer.writerow(row)
