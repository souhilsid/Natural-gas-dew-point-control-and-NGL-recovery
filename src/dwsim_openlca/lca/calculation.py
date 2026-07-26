from __future__ import annotations

from dwsim_openlca.lca.openlca_adapter import MockOpenLCAAdapter
from dwsim_openlca.processing.schema import NormalizedInventory


def calculate_mock_impacts(inventory: NormalizedInventory) -> dict[str, float]:
    return MockOpenLCAAdapter().calculate_impacts(inventory)

