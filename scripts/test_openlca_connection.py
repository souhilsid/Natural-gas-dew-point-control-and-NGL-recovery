from __future__ import annotations

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from dwsim_openlca.config import load_project_config
from dwsim_openlca.lca.openlca_adapter import test_openlca_connection


def main() -> None:
    config = load_project_config()["openlca"]
    info = test_openlca_connection(config["ipc_host"], int(config["ipc_port"]))
    print(info)


if __name__ == "__main__":
    main()

