from __future__ import annotations

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from dwsim_openlca.config import load_project_config
from dwsim_openlca.lca.provider_discovery import discover_provider_candidates_via_ipc


if __name__ == "__main__":
    config = load_project_config()["openlca"]
    print(
        discover_provider_candidates_via_ipc(
            ROOT / "outputs" / "openlca" / "provider_candidates.csv",
            config["ipc_host"],
            int(config["ipc_port"]),
        )
    )
