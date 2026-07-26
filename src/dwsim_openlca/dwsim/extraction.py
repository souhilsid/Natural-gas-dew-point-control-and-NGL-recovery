from __future__ import annotations


def normalize_power_sign(consumed_kw: float, recovered_kw: float = 0.0) -> float:
    return consumed_kw - recovered_kw

