from __future__ import annotations

import pandas as pd


def nondominated_minimize(df: pd.DataFrame, objective_columns: list[str]) -> pd.DataFrame:
    mask = []
    values = df[objective_columns].to_numpy()
    for i, row in enumerate(values):
        dominated = False
        for j, other in enumerate(values):
            if i == j:
                continue
            if (other <= row).all() and (other < row).any():
                dominated = True
                break
        mask.append(not dominated)
    return df.loc[mask].copy()

