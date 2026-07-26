from __future__ import annotations

from pathlib import Path

import pandas as pd


REQUIRED_COLUMNS = {
    "scenario_id",
    "technology",
    "feed_kg_h",
    "sales_gas_kg_h",
    "ngl_kg_h",
    "vent_kg_h",
    "net_power_kw",
    "vent_methane_kg_h",
    "vent_co2_kg_h",
}


def read_dwsim_export_csv(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path)
    missing = REQUIRED_COLUMNS.difference(df.columns)
    if missing:
        raise ValueError(f"DWSIM fallback CSV is missing required columns: {sorted(missing)}")
    return df

