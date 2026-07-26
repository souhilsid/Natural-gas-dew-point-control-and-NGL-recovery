from __future__ import annotations

import random


def random_cases(bounds: dict[str, tuple[float, float]], n: int, seed: int = 42) -> list[dict[str, float]]:
    rng = random.Random(seed)
    return [{key: rng.uniform(low, high) for key, (low, high) in bounds.items()} for _ in range(n)]

