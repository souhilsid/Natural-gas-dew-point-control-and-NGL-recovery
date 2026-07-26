from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import yaml


ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "outputs" / "tables" / "scenario_results.csv"
FIGURES = ROOT / "outputs" / "figures"
OPENLCA_CONFIG = ROOT / "config" / "openlca.yaml"


LABELS = {
    "mechanical_refrigeration": "Mechanical\nrefrigeration",
    "jt_expansion": "JT\nexpansion",
    "turboexpander": "Turboexpander",
}

COLORS = {
    "mechanical_refrigeration": "#2F6F73",
    "jt_expansion": "#B66A3C",
    "turboexpander": "#5F6D8C",
}

LCA_COLUMNS = {
    "climate_change_kg_co2eq_per_fu": ("Climate\nchange", "Global warming"),
    "fossil_resource_indicator": ("Fossil\nresources", "Fossil resource scarcity"),
    "acidification_indicator": ("Acidification", "Terrestrial acidification"),
    "particulate_matter_indicator": ("Particulate\nmatter", "Fine particulate matter formation"),
    "water_consumption_indicator": ("Water\nconsumption", "Water consumption"),
    "human_toxicity_indicator": ("Human\ntoxicity", "Human non-carcinogenic toxicity"),
    "freshwater_ecotoxicity_indicator": ("Freshwater\necotoxicity", "Freshwater ecotoxicity"),
}

NORMALIZED_SCORE_SCALE = 1000.0


def ordered_results() -> pd.DataFrame:
    df = pd.read_csv(RESULTS)
    order = ["mechanical_refrigeration", "jt_expansion", "turboexpander"]
    df["technology"] = pd.Categorical(df["technology"], categories=order, ordered=True)
    return df.sort_values("technology").reset_index(drop=True)


def recipe_normalisation_factors() -> tuple[str, dict[str, float]]:
    import olca_ipc
    import olca_schema as o

    config = yaml.safe_load(OPENLCA_CONFIG.read_text(encoding="utf-8"))["openlca"]
    client = olca_ipc.Client(int(config["ipc_port"]))
    method_ref = client.find(o.ImpactMethod, config["lcia_method_name"])
    if method_ref is None:
        raise RuntimeError(f"LCIA method not found in openLCA: {config['lcia_method_name']}")
    method = client.get(o.ImpactMethod, method_ref.id)
    if not method.nw_sets:
        raise RuntimeError(f"No normalisation set is available for LCIA method: {config['lcia_method_name']}")

    nw_set = method.nw_sets[0]
    factors = {
        factor.impact_category.name: float(factor.normalisation_factor)
        for factor in nw_set.factors or []
        if factor.normalisation_factor
    }
    return nw_set.name or "openLCA normalisation set", factors


def method_normalized_lca(df: pd.DataFrame) -> tuple[str, pd.DataFrame, pd.DataFrame]:
    set_name, factors = recipe_normalisation_factors()
    normalised = pd.DataFrame(index=df.index)
    factor_rows = []
    for column, (label, category) in LCA_COLUMNS.items():
        if category not in factors:
            raise RuntimeError(f"Normalisation factor not found for ReCiPe category: {category}")
        factor = factors[category]
        normalised[label] = df[column].astype(float) / factor * NORMALIZED_SCORE_SCALE
        factor_rows.append(
            {
                "result_column": column,
                "chart_label": label.replace("\n", " "),
                "recipe_category": category,
                "normalisation_set": set_name,
                "normalisation_factor": factor,
                "chart_scale_multiplier": NORMALIZED_SCORE_SCALE,
            }
        )
    return set_name, normalised, pd.DataFrame(factor_rows)


def bar(ax, df: pd.DataFrame, column: str, title: str, ylabel: str) -> None:
    labels = [LABELS[str(value)] for value in df["technology"]]
    colors = [COLORS[str(value)] for value in df["technology"]]
    ax.bar(labels, df[column], color=colors)
    ax.set_title(title)
    ax.set_ylabel(ylabel)
    ax.grid(axis="y", alpha=0.25)


def write_dashboard(df: pd.DataFrame) -> None:
    fig, axes = plt.subplots(2, 3, figsize=(14, 8))
    bar(axes[0, 0], df, "electricity_kwh_per_fu", "Electricity Demand", "kWh/FU")
    bar(axes[0, 1], df, "ngl_kg_per_fu", "NGL Output", "kg/FU")
    bar(axes[0, 2], df, "climate_change_kg_co2eq_per_fu", "Climate Change", "kg CO2-eq/FU")
    bar(axes[1, 0], df, "sales_gas_recovery_percent", "Sales-Gas Recovery", "%")
    bar(axes[1, 1], df, "methane_recovery_percent", "Methane Recovery", "%")
    bar(axes[1, 2], df, "hydrocarbon_dew_point_c", "Hydrocarbon Dew Point", "deg C")
    axes[1, 2].axhline(-5.0, color="#8A1C1C", linewidth=1.6, linestyle="--", label="Target -5 C")
    axes[1, 2].legend(frameon=False)
    fig.suptitle("DWSIM-openLCA Process Comparison, Functional Unit: 1,000 kg Sales Gas", fontsize=14)
    fig.tight_layout()
    fig.savefig(FIGURES / "process_comparison_dashboard.png", dpi=220)
    plt.close(fig)


def write_tradeoff(df: pd.DataFrame, x: str, y: str, filename: str, xlabel: str, ylabel: str, title: str) -> None:
    fig, ax = plt.subplots(figsize=(7, 5))
    for _, row in df.iterrows():
        tech = str(row["technology"])
        ax.scatter(row[x], row[y], s=130, color=COLORS[tech])
        ax.annotate(LABELS[tech].replace("\n", " "), (row[x], row[y]), xytext=(7, 5), textcoords="offset points")
    ax.set_title(title)
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    ax.grid(alpha=0.25)
    fig.tight_layout()
    fig.savefig(FIGURES / filename, dpi=220)
    plt.close(fig)


def write_recovery_grouped(df: pd.DataFrame) -> None:
    fig, ax = plt.subplots(figsize=(8, 5))
    labels = [LABELS[str(value)] for value in df["technology"]]
    x = range(len(df))
    width = 0.32
    ax.bar([i - width / 2 for i in x], df["sales_gas_recovery_percent"], width, label="Sales gas", color="#2F6F73")
    ax.bar([i + width / 2 for i in x], df["methane_recovery_percent"], width, label="Methane", color="#5F6D8C")
    ax.set_xticks(list(x), labels)
    ax.set_ylabel("Recovery (%)")
    ax.set_title("Product Recovery Comparison")
    ax.grid(axis="y", alpha=0.25)
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(FIGURES / "recovery_comparison_grouped.png", dpi=220)
    plt.close(fig)


def write_lca_grouped_bar(df: pd.DataFrame) -> None:
    set_name, normalized, factor_table = method_normalized_lca(df)
    factor_table.to_csv(FIGURES / "lca_normalisation_factors_used.csv", index=False)

    fig, ax = plt.subplots(figsize=(12, 6))
    x = list(range(len(normalized.columns)))
    width = 0.24
    offsets = [-width, 0.0, width]

    for index, (_, row) in enumerate(df.iterrows()):
        tech = str(row["technology"])
        ax.bar(
            [position + offsets[index] for position in x],
            normalized.iloc[index],
            width,
            label=LABELS[tech].replace("\n", " "),
            color=COLORS[tech],
        )

    ax.set_xticks(x, list(normalized.columns))
    ax.set_ylabel("Normalized score x 1,000")
    ax.set_title(f"LCA Results Comparison by Process, ReCiPe 2016 Midpoint (H), {set_name}")
    ax.grid(axis="y", alpha=0.25)
    ax.legend(frameon=False, ncols=3, loc="upper center", bbox_to_anchor=(0.5, -0.14))
    ax.text(
        0.0,
        -0.24,
        "Lower bars indicate lower impact. Scores = characterized result / ReCiPe normalisation factor x 1,000.",
        transform=ax.transAxes,
        fontsize=9,
        color="#444444",
    )
    fig.tight_layout()
    fig.savefig(FIGURES / "lca_results_grouped_bar.png", dpi=220)
    plt.close(fig)


def write_presentation_dashboard(df: pd.DataFrame) -> None:
    fig = plt.figure(figsize=(16, 10))
    grid = fig.add_gridspec(2, 3, height_ratios=[1.2, 1.0])
    ax_lca = fig.add_subplot(grid[0, :])
    ax_climate = fig.add_subplot(grid[1, 0])
    ax_energy_ngl = fig.add_subplot(grid[1, 1])
    ax_recovery_dew = fig.add_subplot(grid[1, 2])

    set_name, normalized, factor_table = method_normalized_lca(df)
    factor_table.to_csv(FIGURES / "lca_normalisation_factors_used.csv", index=False)
    x = list(range(len(normalized.columns)))
    width = 0.24
    offsets = [-width, 0.0, width]

    for index, (_, row) in enumerate(df.iterrows()):
        tech = str(row["technology"])
        label = LABELS[tech].replace("\n", " ")
        ax_lca.bar(
            [position + offsets[index] for position in x],
            normalized.iloc[index],
            width,
            label=label,
            color=COLORS[tech],
        )

    ax_lca.set_xticks(x, list(normalized.columns))
    ax_lca.set_ylabel("Normalized score x 1,000")
    ax_lca.set_title(f"LCA Impact Categories, ReCiPe 2016 Midpoint (H), {set_name}")
    ax_lca.grid(axis="y", alpha=0.25)
    ax_lca.legend(frameon=False, ncols=3, loc="upper right")

    tech_labels = [LABELS[str(value)] for value in df["technology"]]
    tech_colors = [COLORS[str(value)] for value in df["technology"]]

    ax_climate.bar(tech_labels, df["climate_change_kg_co2eq_per_fu"], color=tech_colors)
    ax_climate.set_title("Climate Change")
    ax_climate.set_ylabel("kg CO2-eq/FU")
    ax_climate.grid(axis="y", alpha=0.25)

    x2 = list(range(len(df)))
    ax_energy_ngl.bar(
        [position - 0.18 for position in x2],
        df["electricity_kwh_per_fu"],
        0.36,
        label="Electricity (kWh/FU)",
        color="#5F6D8C",
    )
    ax_energy_ngl_twin = ax_energy_ngl.twinx()
    ax_energy_ngl_twin.bar(
        [position + 0.18 for position in x2],
        df["ngl_kg_per_fu"],
        0.36,
        label="NGL (kg/FU)",
        color="#2F6F73",
    )
    ax_energy_ngl.set_xticks(x2, tech_labels)
    ax_energy_ngl.set_title("Energy Demand and NGL Output")
    ax_energy_ngl.set_ylabel("kWh/FU")
    ax_energy_ngl_twin.set_ylabel("kg/FU")
    ax_energy_ngl.grid(axis="y", alpha=0.25)
    lines1, labels1 = ax_energy_ngl.get_legend_handles_labels()
    lines2, labels2 = ax_energy_ngl_twin.get_legend_handles_labels()
    ax_energy_ngl.legend(lines1 + lines2, labels1 + labels2, frameon=False, loc="upper right")

    ax_recovery_dew.scatter(
        df["sales_gas_recovery_percent"],
        df["hydrocarbon_dew_point_c"],
        s=150,
        color=tech_colors,
    )
    for _, row in df.iterrows():
        tech = str(row["technology"])
        ax_recovery_dew.annotate(
            LABELS[tech].replace("\n", " "),
            (row["sales_gas_recovery_percent"], row["hydrocarbon_dew_point_c"]),
            xytext=(7, 5),
            textcoords="offset points",
        )
    ax_recovery_dew.axhline(-5.0, color="#8A1C1C", linewidth=1.6, linestyle="--", label="Dew point target -5 C")
    ax_recovery_dew.set_title("DWSIM Dew Point vs Sales-Gas Recovery")
    ax_recovery_dew.set_xlabel("Sales-gas recovery (%)")
    ax_recovery_dew.set_ylabel("Hydrocarbon dew point (deg C)")
    ax_recovery_dew.grid(alpha=0.25)
    ax_recovery_dew.legend(frameon=False, loc="lower right")

    fig.suptitle("NGL Recovery Process Comparison: DWSIM + openLCA Results", fontsize=16)
    fig.text(
        0.5,
        0.02,
        "Functional unit: 1,000 kg sales gas. LCA bars use method-based normalisation: characterized result / ReCiPe normalisation factor x 1,000.",
        ha="center",
        fontsize=10,
        color="#444444",
    )
    fig.tight_layout(rect=(0, 0.04, 1, 0.96))
    fig.savefig(FIGURES / "process_comparison_presentation_dashboard.png", dpi=220)
    plt.close(fig)


def main() -> None:
    FIGURES.mkdir(parents=True, exist_ok=True)
    df = ordered_results()
    write_dashboard(df)
    write_tradeoff(
        df,
        "ngl_kg_per_fu",
        "climate_change_kg_co2eq_per_fu",
        "climate_vs_ngl_tradeoff.png",
        "NGL output (kg/FU)",
        "Climate change (kg CO2-eq/FU)",
        "Climate Impact vs NGL Output",
    )
    write_tradeoff(
        df,
        "ngl_kg_per_fu",
        "electricity_kwh_per_fu",
        "electricity_vs_ngl_tradeoff.png",
        "NGL output (kg/FU)",
        "Electricity demand (kWh/FU)",
        "Electricity Demand vs NGL Output",
    )
    write_tradeoff(
        df,
        "sales_gas_recovery_percent",
        "hydrocarbon_dew_point_c",
        "dewpoint_vs_sales_recovery.png",
        "Sales-gas recovery (%)",
        "Hydrocarbon dew point (deg C)",
        "DWSIM Dew Point vs Sales-Gas Recovery",
    )
    write_recovery_grouped(df)
    write_lca_grouped_bar(df)
    write_presentation_dashboard(df)
    print(f"Wrote comparison graphs to {FIGURES}")


if __name__ == "__main__":
    main()
