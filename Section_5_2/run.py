"""Run the Section_5_2 CirTV experiment."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "Tool/scripts"))
from run_cirtv import main

if __name__ == "__main__":
    main(ROOT / "Section_5_2/Benchmarks/manifest.csv", seconds_default=1800, modeling_default=1800)
