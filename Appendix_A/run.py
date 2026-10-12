"""Run the Appendix_A CirTV experiment."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "Tool/scripts"))
from run_cirtv import main

if __name__ == "__main__":
    main(ROOT / "Appendix_A/manifest.csv", seconds_default=600, modeling_default=None)
