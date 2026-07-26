from __future__ import annotations

from dwsim_openlca.processing.schema import ScenarioAssessment


def scenario_satisfies_basic_constraints(row: ScenarioAssessment, constraints: dict[str, float | bool]) -> bool:
    return (
        row.converged
        and row.sales_gas_pressure_bar >= float(constraints["minimum_sales_gas_pressure_bar"])
        and row.sales_gas_temperature_c <= float(constraints["maximum_sales_gas_temperature_c"])
        and row.hydrocarbon_dew_point_c <= float(constraints["maximum_hydrocarbon_dew_point_c"])
        and row.methane_recovery_percent >= float(constraints["minimum_methane_recovery_percent"])
        and row.sales_gas_recovery_percent >= float(constraints["minimum_sales_gas_recovery_percent"])
    )

