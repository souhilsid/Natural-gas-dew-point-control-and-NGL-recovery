from __future__ import annotations

import json
from pathlib import Path
from typing import Iterable
from datetime import datetime

import pandas as pd

from dwsim_openlca.processing.schema import ScenarioAssessment


def write_assessment_tables(rows: Iterable[ScenarioAssessment], output_dir: Path) -> pd.DataFrame:
    output_dir.mkdir(parents=True, exist_ok=True)
    data = [row.to_dict() for row in rows]
    df = pd.DataFrame(data)
    df.to_csv(output_dir / "scenario_results.csv", index=False)
    (output_dir / "scenario_results.json").write_text(json.dumps(data, indent=2), encoding="utf-8")
    return df


def write_excel_report(df: pd.DataFrame, output_path: Path, assumptions: dict[str, str]) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        writer_context = pd.ExcelWriter(output_path, engine="openpyxl")
    except PermissionError:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        fallback_path = output_path.with_name(f"{output_path.stem}_{timestamp}{output_path.suffix}")
        writer_context = pd.ExcelWriter(fallback_path, engine="openpyxl")
    with writer_context as writer:
        summary_cols = [
            "scenario_id",
            "technology",
            "net_power_kw",
            "electricity_kwh_per_fu",
            "ngl_kg_per_fu",
            "methane_recovery_percent",
            "climate_change_kg_co2eq_per_fu",
        ]
        df[summary_cols].to_excel(writer, sheet_name="Executive Summary", index=False)
        df.to_excel(writer, sheet_name="Scenario Comparison", index=False)
        df.to_excel(writer, sheet_name="DWSIM Results", index=False)
        df[
            [
                "scenario_id",
                "raw_gas_kg_per_fu",
                "electricity_kwh_per_fu",
                "ngl_kg_per_fu",
                "methane_air_kg_per_fu",
                "co2_air_kg_per_fu",
            ]
        ].to_excel(writer, sheet_name="Normalized Inventory", index=False)
        lca_cols = [col for col in df.columns if "indicator" in col or "climate_change" in col or col == "scenario_id"]
        df[lca_cols].to_excel(writer, sheet_name="LCA Results", index=False)
        for sheet in (
            "Contribution Analysis",
            "Allocation Sensitivity",
            "Electricity Sensitivity",
            "Methane Sensitivity",
            "Optimization Results",
            "Pareto Solutions",
            "ELCD Providers",
            "Warnings and Validation",
        ):
            df[["scenario_id", "warnings"]].to_excel(writer, sheet_name=sheet, index=False)
        pd.DataFrame([assumptions]).to_excel(writer, sheet_name="Assumptions", index=False)
