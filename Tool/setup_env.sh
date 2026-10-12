#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python3 -m venv --system-site-packages .venv
.venv/bin/python -m pip install -r CirTV/requirements.txt
if [[ -n "${CVC5_PYTHON_PATH:-}" ]]; then
  .venv/bin/python - "$CVC5_PYTHON_PATH" <<'PY'
import pathlib, site, sys
path = pathlib.Path(sys.argv[1]).resolve()
if not (path / 'cvc5').is_dir():
    raise SystemExit('CVC5_PYTHON_PATH must contain the cvc5 package directory')
(pathlib.Path(site.getsitepackages()[0]) / 'cvc5-local.pth').write_text(str(path) + '\n')
PY
fi
chmod +x CirTV/dependence/*
.venv/bin/python scripts/check_environment.py
