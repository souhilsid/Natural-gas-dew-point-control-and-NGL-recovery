from __future__ import annotations

import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import olca_ipc
import olca_schema as o

from dwsim_openlca.config import load_project_config


def main() -> None:
    config = load_project_config()["openlca"]
    client = olca_ipc.Client(int(config["ipc_port"]))
    method = client.find(o.ImpactMethod, config["lcia_method_name"])
    report = {
        "method": {
            "name": config["lcia_method_name"],
            "found": method is not None,
            "id": getattr(method, "id", None),
        },
        "product_systems": {},
    }
    for technology, name in config["product_systems"].items():
        ref = client.find(o.ProductSystem, name)
        report["product_systems"][technology] = {
            "name": name,
            "found": ref is not None,
            "id": getattr(ref, "id", None),
        }
    output = ROOT / "outputs" / "openlca" / "openlca_foreground_check.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
