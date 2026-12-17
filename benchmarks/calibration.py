"""Controlled simulation of date-aware marginal 90% prediction interval coverage."""

import numpy as np
import pandas as pd
from skpro.distributions import NormalMixture


def calibration(seed=21, events=1000):
    """Evaluate a known three-date mixture against independently simulated events."""
    rng = np.random.default_rng(seed)
    offsets = rng.choice(3, size=events, p=[0.2, 0.6, 0.2])
    means = np.full((events, 3), 100.0)
    means[np.arange(events), offsets] = 80
    observations = means + rng.normal(0, 5, means.shape)
    conditional_means = np.tile(
        np.array([[80, 100, 100], [100, 80, 100], [100, 100, 80]]), (events, 1)
    )
    weights = np.tile([0.2, 0.6, 0.2], (events * 3, 1))
    index = pd.RangeIndex(events * 3)
    mixture = NormalMixture(
        pi=weights, mu=conditional_means, sigma=5, index=index, columns=["load"]
    )
    lower = mixture.ppf(0.05).to_numpy().ravel()
    upper = mixture.ppf(0.95).to_numpy().ravel()
    observed = observations.ravel()
    actual_holiday = (np.arange(3)[None, :] == offsets[:, None]).ravel()
    covered = (observed >= lower) & (observed <= upper)
    return {
        "all_coverage": float(covered.mean()),
        "holiday_coverage": float(covered[actual_holiday].mean()),
        "mean_interval_width": float((upper - lower).mean()),
    }


def rolling_coverage(predictions, min_samples=30, level=0.9):
    """Score intervals using only absolute errors from already observed forecasts."""
    bands = []
    for name, group in predictions.groupby("model"):
        group = group.sort_values(["origin", "timestamp"])
        for origin, future in group.groupby("origin"):
            known = group.loc[group["timestamp"].dt.date <= origin, "absolute_error"].to_numpy()
            if len(known) < min_samples:
                continue
            rank = min(len(known), int(np.ceil((len(known) + 1) * level)))
            half_width = np.partition(known, rank - 1)[rank - 1]
            bands.append(
                pd.DataFrame(
                    {
                        "model": name,
                        "category": future["category"],
                        "covered": future["absolute_error"] <= half_width,
                        "width": 2 * half_width,
                    }
                )
            )
    if not bands:
        raise ValueError("There are too few previously observed predictions")
    return (
        pd.concat(bands)
        .groupby(["model", "category"])
        .agg(coverage=("covered", "mean"), count=("covered", "size"), mean_width=("width", "mean"))
    )


if __name__ == "__main__":
    print(calibration())
