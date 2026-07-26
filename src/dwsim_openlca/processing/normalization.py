from __future__ import annotations

from dwsim_openlca.exceptions import FunctionalUnitError
from dwsim_openlca.processing.schema import DWSIMScenarioResult, NormalizedInventory


def normalize_to_functional_unit(
    result: DWSIMScenarioResult,
    functional_unit_kg_sales_gas: float,
    cooling_water_kg_per_fu: float = 0.0,
    fuel_gas_kg_per_fu: float = 0.0,
) -> NormalizedInventory:
    if result.sales_gas_kg_h <= 0:
        raise FunctionalUnitError(
            f"Scenario {result.scenario_id} has non-positive sales-gas flow "
            f"({result.sales_gas_kg_h} kg/h); cannot normalize."
        )
    factor = functional_unit_kg_sales_gas / result.sales_gas_kg_h
    if result.net_power_kw < 0:
        result.warnings.append(
            "Net electricity is negative; result assumes useful exported/recovered power."
        )
    return NormalizedInventory(
        scenario_id=result.scenario_id,
        technology=result.technology,
        normalization_factor_h_per_fu=factor,
        raw_gas_input_kg_per_fu=result.feed_kg_h * factor,
        electricity_kwh_per_fu=result.net_power_kw * factor,
        fuel_gas_kg_per_fu=fuel_gas_kg_per_fu,
        cooling_water_kg_per_fu=cooling_water_kg_per_fu,
        methane_vent_kg_per_fu=result.vent_components.methane_kg_h * factor,
        co2_vent_kg_per_fu=result.vent_components.carbon_dioxide_kg_h * factor,
        ngl_output_kg_per_fu=result.ngl_kg_h * factor,
    )

