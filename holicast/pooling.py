"""Shrink small group estimates toward a common holiday effect."""

import pandas as pd


def partial_pool(effects: pd.DataFrame, strength: float = 5) -> pd.DataFrame:
    """Pool observed, baseline-adjusted holiday effects by country and event.

    Each input row is one observed effect, already restricted to the training window.
    """
    if strength < 0:
        raise ValueError("strength must be non-negative")
    if effects.empty:
        raise ValueError("At least one observed effect is required")
    groups = effects.groupby(["country", "holiday"])["effect"].agg(["mean", "count"])
    common = effects.groupby("holiday")["effect"].mean()
    groups["pooled_effect"] = (
        groups["mean"] * groups["count"]
        + strength * groups.index.get_level_values("holiday").map(common)
    ) / (groups["count"] + strength)
    return groups
