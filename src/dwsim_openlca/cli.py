from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

import typer
from rich import print

from dwsim_openlca.config import PROJECT_ROOT, load_project_config
from dwsim_openlca.dwsim.discovery import find_dwsim_installations
from dwsim_openlca.exceptions import ProjectError
from dwsim_openlca.lca.openlca_adapter import test_openlca_connection
from dwsim_openlca.lca.provider_discovery import discover_provider_candidates_via_ipc
from dwsim_openlca.workflow import run_mock_base_cases, run_real_base_cases

app = typer.Typer(help="DWSIM-openLCA NGL assessment workflow.")


@app.command()
def detect() -> None:
    """Detect DWSIM candidates and test openLCA IPC socket availability."""
    config = load_project_config()
    dwsim = [item.to_dict() for item in find_dwsim_installations()]
    olca_cfg = config["openlca"]
    openlca = asdict(test_openlca_connection(olca_cfg["ipc_host"], int(olca_cfg["ipc_port"])))
    report = {"dwsim_installations": dwsim, "openlca": openlca}
    output = PROJECT_ROOT / "outputs" / "logs" / "installation_detection.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(report)
    print(f"Wrote {output}")


@app.command("inspect-dwsim")
def inspect_dwsim() -> None:
    """List local DWSIM DLL candidates without assuming API names."""
    installations = find_dwsim_installations()
    if not installations:
        print("[yellow]No DWSIM installation was found in common paths.[/yellow]")
        return
    for installation in installations:
        print(installation.to_dict())


@app.command("test-openlca")
def test_openlca() -> None:
    """Check openLCA IPC socket and Python package availability."""
    config = load_project_config()["openlca"]
    info = test_openlca_connection(config["ipc_host"], int(config["ipc_port"]))
    print(asdict(info))


@app.command("discover-providers")
def discover_providers() -> None:
    """Create a provider candidate template for ELCD matching."""
    config = load_project_config()["openlca"]
    output = discover_provider_candidates_via_ipc(
        PROJECT_ROOT / "outputs" / "openlca" / "provider_candidates.csv",
        config["ipc_host"],
        int(config["ipc_port"]),
    )
    print(f"Wrote {output}")


@app.command("run-base-cases")
def run_base_cases() -> None:
    """Run real DWSIM and real openLCA base cases. No synthetic fallback is used."""
    try:
        rows = run_real_base_cases()
    except ProjectError as exc:
        print(f"[red]{exc}[/red]")
        raise typer.Exit(code=1) from exc
    print(f"Completed {len(rows)} real base cases.")


@app.command("run-mock-base-cases")
def run_mock_cases() -> None:
    """Run deterministic synthetic workflow for software tests only."""
    rows = run_mock_base_cases()
    print(f"Completed {len(rows)} mock base cases.")


@app.command()
def report() -> None:
    """Regenerate report artifacts from the mock workflow."""
    rows = run_mock_base_cases()
    print(f"Regenerated reports from {len(rows)} mock rows.")


if __name__ == "__main__":
    app()
