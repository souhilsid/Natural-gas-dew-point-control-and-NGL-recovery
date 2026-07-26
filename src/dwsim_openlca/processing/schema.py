from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any


@dataclass(slots=True)
class StreamComponentResult:
    methane_kg_h: float = 0.0
    ethane_kg_h: float = 0.0
    propane_kg_h: float = 0.0
    carbon_dioxide_kg_h: float = 0.0
    butane_plus_kg_h: float = 0.0


@dataclass(slots=True)
class DWSIMScenarioResult:
    scenario_id: str
    technology: str
    dwsim_file: str
    converged: bool
    feed_kg_h: float
    sales_gas_kg_h: float
    ngl_kg_h: float
    vent_kg_h: float
    feed_components: StreamComponentResult
    sales_gas_components: StreamComponentResult
    ngl_components: StreamComponentResult
    vent_components: StreamComponentResult
    compressor_power_kw: float = 0.0
    refrigeration_power_kw: float = 0.0
    recompressor_power_kw: float = 0.0
    expander_power_kw: float = 0.0
    auxiliary_power_kw: float = 0.0
    heat_exchanger_duty_kw: float = 0.0
    chiller_duty_kw: float = 0.0
    sales_gas_pressure_bar: float = 65.0
    sales_gas_temperature_c: float = 40.0
    hydrocarbon_dew_point_c: float = -5.0
    warnings: list[str] = field(default_factory=list)
    execution_seconds: float = 0.0

    @property
    def net_power_kw(self) -> float:
        return (
            self.compressor_power_kw
            + self.refrigeration_power_kw
            + self.recompressor_power_kw
            + self.auxiliary_power_kw
            - self.expander_power_kw
        )


@dataclass(slots=True)
class NormalizedInventory:
    scenario_id: str
    technology: str
    normalization_factor_h_per_fu: float
    raw_gas_input_kg_per_fu: float
    electricity_kwh_per_fu: float
    fuel_gas_kg_per_fu: float
    cooling_water_kg_per_fu: float
    methane_vent_kg_per_fu: float
    co2_vent_kg_per_fu: float
    ngl_output_kg_per_fu: float

    @property
    def raw_gas_input_kg_per_kg(self) -> float:
        return self.raw_gas_input_kg_per_fu / 1000.0

    @property
    def electricity_kwh_per_kg(self) -> float:
        return self.electricity_kwh_per_fu / 1000.0

    @property
    def fuel_gas_kg_per_kg(self) -> float:
        return self.fuel_gas_kg_per_fu / 1000.0

    @property
    def cooling_water_kg_per_kg(self) -> float:
        return self.cooling_water_kg_per_fu / 1000.0

    @property
    def methane_vent_kg_per_kg(self) -> float:
        return self.methane_vent_kg_per_fu / 1000.0

    @property
    def co2_vent_kg_per_kg(self) -> float:
        return self.co2_vent_kg_per_fu / 1000.0

    @property
    def ngl_output_kg_per_kg(self) -> float:
        return self.ngl_output_kg_per_fu / 1000.0


@dataclass(slots=True)
class ScenarioAssessment:
    scenario_id: str
    technology: str
    timestamp: str
    dwsim_file: str
    dwsim_version: str
    openlca_version: str
    openlca_database: str
    lcia_method: str
    converged: bool
    mass_balance_error: float
    feed_kg_h: float
    sales_gas_kg_h: float
    ngl_kg_h: float
    vent_kg_h: float
    methane_recovery_percent: float
    sales_gas_recovery_percent: float
    propane_recovery_percent: float
    butane_plus_recovery_percent: float
    compressor_power_kw: float
    refrigeration_power_kw: float
    recompressor_power_kw: float
    expander_power_kw: float
    net_power_kw: float
    electricity_kwh_per_fu: float
    raw_gas_kg_per_fu: float
    ngl_kg_per_fu: float
    methane_air_kg_per_fu: float
    co2_air_kg_per_fu: float
    sales_gas_pressure_bar: float
    sales_gas_temperature_c: float
    hydrocarbon_dew_point_c: float
    allocation_method: str
    allocation_factor_sales_gas: float
    climate_change_kg_co2eq_per_fu: float | None
    fossil_resource_indicator: float | None
    acidification_indicator: float | None
    particulate_matter_indicator: float | None
    water_consumption_indicator: float | None
    human_toxicity_indicator: float | None
    freshwater_ecotoxicity_indicator: float | None
    warnings: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def utc_timestamp() -> str:
    return datetime.now(timezone.utc).isoformat()
