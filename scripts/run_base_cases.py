from __future__ import annotations

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from dwsim_openlca.workflow import run_real_base_cases


if __name__ == "__main__":
    rows = run_real_base_cases(ROOT)
    print(f"Completed {len(rows)} real base cases.")
