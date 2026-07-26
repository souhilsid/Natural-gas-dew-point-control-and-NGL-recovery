from __future__ import annotations

from dwsim_openlca.processing.balances import relative_mass_balance_error
from dwsim_openlca.processing.schema import DWSIMScenarioResult


def validate_dwsim_result(result: DWSIMScenarioResult, maximum_relative_error: float) -> list[str]:
    warnings = list(result.warnings)
    if not result.converged:
        warnings.append("DWSIM scenario did not converge.")
    if relative_mass_balance_error(result) > maximum_relative_error:
        warnings.append("Mass-balance residual exceeds configured tolerance.")
    if result.net_power_kw < 0:
        warnings.append("Net electricity is negative; energy export assumption must be documented.")
    return warnings

