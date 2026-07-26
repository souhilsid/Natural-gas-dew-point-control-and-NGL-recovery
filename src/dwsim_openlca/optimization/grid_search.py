from __future__ import annotations

from itertools import product
from typing import Iterable


def grid_cases(space: dict[str, Iterable[float]]) -> list[dict[str, float]]:
    keys = list(space)
    return [dict(zip(keys, values)) for values in product(*(space[key] for key in keys))]

