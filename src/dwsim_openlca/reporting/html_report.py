from __future__ import annotations

from pathlib import Path

import pandas as pd
from jinja2 import Template


HTML_TEMPLATE = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>DWSIM-openLCA NGL Assessment</title>
  <style>
    body { font-family: Arial, sans-serif; margin: 32px; color: #1f2933; }
    table { border-collapse: collapse; width: 100%; font-size: 13px; }
    th, td { border: 1px solid #ccd6dd; padding: 6px 8px; text-align: right; }
    th:first-child, td:first-child, th:nth-child(2), td:nth-child(2) { text-align: left; }
    th { background: #eef3f4; }
    .notice { border-left: 4px solid #B66A3C; padding: 8px 12px; background: #fff7f0; }
  </style>
</head>
<body>
  <h1>DWSIM-openLCA Comparative Assessment and Optimization of Natural-Gas Dew-Point Control and NGL Recovery</h1>
  <p class="notice">Environmental results are screening-level estimates based on DWSIM foreground calculations and ELCD 3.2 European background datasets. The results are intended primarily for comparative process evaluation and do not represent a verified Qatar-specific life-cycle assessment.</p>
  <h2>Executive Summary</h2>
  {{ table }}
  <h2>Functional Unit</h2>
  <p>1,000 kg of on-specification sales gas. Mock results are synthetic and must not be interpreted as real simulation results.</p>
  <h2>Limitations</h2>
  <p>Real DWSIM and openLCA calculations require verified local APIs, selected ELCD providers, foreground process setup, and an installed LCIA method.</p>
</body>
</html>
"""


def write_html_report(df: pd.DataFrame, output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    columns = [
        "scenario_id",
        "technology",
        "electricity_kwh_per_fu",
        "ngl_kg_per_fu",
        "methane_recovery_percent",
        "climate_change_kg_co2eq_per_fu",
    ]
    table = df[columns].to_html(index=False, float_format=lambda value: f"{value:.3f}")
    output_path.write_text(Template(HTML_TEMPLATE).render(table=table), encoding="utf-8")

