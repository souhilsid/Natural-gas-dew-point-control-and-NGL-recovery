from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from dwsim_openlca.config import load_project_config
from dwsim_openlca.dwsim.discovery import find_dwsim_installations
from dwsim_openlca.lca.openlca_adapter import test_openlca_connection


def main() -> None:
    config = load_project_config()
    olca = config["openlca"]
    report = {
        "dwsim_installations": [item.to_dict() for item in find_dwsim_installations()],
        "openlca": asdict(test_openlca_connection(olca["ipc_host"], int(olca["ipc_port"]))),
    }
    output = ROOT / "outputs" / "logs" / "installation_detection.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
