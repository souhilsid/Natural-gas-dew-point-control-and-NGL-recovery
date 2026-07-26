from __future__ import annotations


def mass_allocation_factor_sales_gas(sales_gas_kg: float, ngl_kg: float) -> float:
    total = sales_gas_kg + ngl_kg
    if total <= 0:
        raise ValueError("Product mass total must be positive for allocation.")
    return sales_gas_kg / total

