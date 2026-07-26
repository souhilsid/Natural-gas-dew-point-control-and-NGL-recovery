from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from dwsim_openlca.exceptions import InventoryValidationError


PROJECT_ROOT = Path(__file__).resolve().parents[2]


def load_yaml(path: str | Path) -> dict[str, Any]:
    file_path = Path(path)
    if not file_path.is_absolute():
        file_path = PROJECT_ROOT / file_path
    with file_path.open("r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle) or {}
    if not isinstance(data, dict):
        raise ValueError(f"Expected YAML mapping in {file_path}")
    return data


def load_project_config() -> dict[str, Any]:
    merged: dict[str, Any] = {}
    for relative in (
        "config/project.yaml",
        "config/feed.yaml",
        "config/scenarios.yaml",
        "config/dwsim_objects.yaml",
        "config/openlca.yaml",
    ):
        merged.update(load_yaml(relative))
    return merged


def validate_feed_composition(feed_config: dict[str, Any]) -> dict[str, float]:
    feed = feed_config["feed"]
    composition = dict(feed["composition_mol_fraction"])
    total = sum(float(value) for value in composition.values())
    if abs(total - 1.0) <= 1e-8:
        return {key: float(value) for key, value in composition.items()}
    if feed.get("normalize_composition_if_needed", False):
        return {key: float(value) / total for key, value in composition.items()}
    raise InventoryValidationError(
        f"Feed mole fractions sum to {total:.8f}, not 1.0. "
        "Set feed.normalize_composition_if_needed=true only when intentional."
    )

