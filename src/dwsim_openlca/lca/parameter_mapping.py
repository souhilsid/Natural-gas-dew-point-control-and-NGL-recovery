from __future__ import annotations

from dataclasses import asdict
from typing import Any

from dwsim_openlca.exceptions import OpenLCAParameterError
from dwsim_openlca.processing.schema import NormalizedInventory


def map_inventory_to_openlca_parameters(
    inventory: NormalizedInventory,
    mapping: dict[str, str],
) -> dict[str, float]:
    values: dict[str, Any] = asdict(inventory)
    for name in (
        "raw_gas_input_kg_per_kg",
        "electricity_kwh_per_kg",
        "fuel_gas_kg_per_kg",
        "cooling_water_kg_per_kg",
        "methane_vent_kg_per_kg",
        "co2_vent_kg_per_kg",
        "ngl_output_kg_per_kg",
    ):
        values[name] = getattr(inventory, name)
    parameters: dict[str, float] = {}
    missing: list[str] = []
    for openlca_name, inventory_name in mapping.items():
        if inventory_name not in values:
            missing.append(inventory_name)
            continue
        parameters[openlca_name] = float(values[inventory_name])
    if missing:
        raise OpenLCAParameterError(f"Missing inventory fields for openLCA mapping: {missing}")
    return parameters

