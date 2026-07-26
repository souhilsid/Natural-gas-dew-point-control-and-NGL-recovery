from __future__ import annotations

from dwsim_openlca.processing.schema import DWSIMScenarioResult, StreamComponentResult


def mass_balance_residual(result: DWSIMScenarioResult) -> float:
    return result.feed_kg_h - result.sales_gas_kg_h - result.ngl_kg_h - result.vent_kg_h


def relative_mass_balance_error(result: DWSIMScenarioResult) -> float:
    if result.feed_kg_h <= 0:
        raise ValueError("Feed mass flow must be positive for mass-balance validation.")
    return abs(mass_balance_residual(result)) / result.feed_kg_h


def component_residual(
    feed: StreamComponentResult,
    sales_gas: StreamComponentResult,
    ngl: StreamComponentResult,
    vent: StreamComponentResult,
    component_name: str,
) -> float:
    value = getattr(feed, component_name)
    outlets = getattr(sales_gas, component_name) + getattr(ngl, component_name) + getattr(vent, component_name)
    return value - outlets


def recovery_percent(feed_kg_h: float, recovered_kg_h: float) -> float:
    if feed_kg_h <= 0:
        return 0.0
    return recovered_kg_h / feed_kg_h * 100.0

