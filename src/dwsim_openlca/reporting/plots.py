from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd


def write_basic_figures(df: pd.DataFrame, output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    specs = [
        ("net_power_kw", "Net electricity by technology", "Net electricity (kW)", "net_electricity_by_technology.png"),
        ("ngl_kg_per_fu", "NGL recovery by technology", "NGL output (kg/FU)", "ngl_output_by_technology.png"),
        ("methane_air_kg_per_fu", "Methane loss by technology", "Methane to air (kg CH4/FU)", "methane_loss_by_technology.png"),
        ("climate_change_kg_co2eq_per_fu", "Climate-change impact by technology", "Climate change (kg CO2-eq/FU)", "climate_change_by_technology.png"),
    ]
    for column, title, ylabel, filename in specs:
        fig, ax = plt.subplots(figsize=(7, 4.5))
        ax.bar(df["technology"], df[column], color=["#2F6F73", "#B66A3C", "#5F6D8C"])
        ax.set_title(title)
        ax.set_xlabel("Technology")
        ax.set_ylabel(ylabel)
        ax.tick_params(axis="x", rotation=15)
        fig.tight_layout()
        fig.savefig(output_dir / filename, dpi=180)
        plt.close(fig)

