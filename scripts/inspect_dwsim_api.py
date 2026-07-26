from __future__ import annotations

import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from dwsim_openlca.dwsim.discovery import find_dwsim_installations


def main() -> None:
    installations = find_dwsim_installations()
    report = {
        "note": "This script lists local DLL candidates only. pythonnet reflection is added after confirming compatible Python/DWSIM assemblies.",
        "installations": [item.to_dict() for item in installations],
    }
    output = ROOT / "outputs" / "logs" / "dwsim_api_inspection.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()

