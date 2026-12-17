"""Point-in-time holiday scenarios and probabilistic forecast mixtures."""

from collections import Counter
from dataclasses import dataclass
from datetime import date, timedelta

import numpy as np
import pandas as pd
from skpro.distributions import Mixture, Normal
from sktime.transformations.base import BaseTransformer

from holicast.transformations import civil_dates


@dataclass(frozen=True)
class DateRevision:
    estimated: date
    confirmed: date
    known_at: date


@dataclass(frozen=True)
class Scenario:
    day: date
    weight: float


def date_scenarios(
    estimated: date, cutoff: date, history=(), confirmed=None, confirmation_date=None
) -> tuple[Scenario, ...]:
    if confirmed is not None and confirmation_date is not None and confirmation_date <= cutoff:
        return (Scenario(confirmed, 1.0),)
    counts = Counter({-1: 1, 0: 1, 1: 1})
    latest = {}
    for revision in sorted(history, key=lambda item: item.known_at):
        if revision.known_at <= cutoff and revision.estimated < estimated:
            latest[revision.estimated] = revision
    for revision in latest.values():
        counts[(revision.confirmed - revision.estimated).days] += 1
    total = sum(counts.values())
    return tuple(
        Scenario(estimated + timedelta(days=offset), count / total)
        for offset, count in sorted(counts.items())
    )


class UncertainHoliday(BaseTransformer):
    """Probability of an event on each timestamp, using published revisions only.

    Examples
    --------
    >>> from holicast import UncertainHoliday
    >>> len(UncertainHoliday().scenarios())
    3
    """

    _tags = {
        "scitype:transform-input": "Series",
        "scitype:transform-output": "Series",
        "X_inner_mtype": "pd.DataFrame",
        "fit_is_empty": True,
        "transform-returns-same-time-index": True,
        "capability:missing_values": True,
        "capability:multivariate": True,
        "enforce_index_type": [pd.DatetimeIndex, pd.PeriodIndex],
        "tests:skip_by_name": ["test_categorical_X_passes", "test_categorical_y_raises_error"],
    }

    def __init__(
        self,
        estimated="2025-03-30",
        cutoff="2025-03-01",
        history=(),
        confirmed=None,
        confirmation_date=None,
    ):
        self.estimated = estimated
        self.cutoff = cutoff
        self.history = history
        self.confirmed = confirmed
        self.confirmation_date = confirmation_date
        super().__init__()

    def scenarios(self):
        estimated = (
            date.fromisoformat(self.estimated)
            if isinstance(self.estimated, str)
            else self.estimated
        )
        cutoff = date.fromisoformat(self.cutoff) if isinstance(self.cutoff, str) else self.cutoff
        confirmed = (
            date.fromisoformat(self.confirmed)
            if isinstance(self.confirmed, str)
            else self.confirmed
        )
        confirmation_date = (
            date.fromisoformat(self.confirmation_date)
            if isinstance(self.confirmation_date, str)
            else self.confirmation_date
        )
        return date_scenarios(estimated, cutoff, self.history, confirmed, confirmation_date)

    def _transform(self, X, y=None):
        weights = {scenario.day: scenario.weight for scenario in self.scenarios()}
        return pd.DataFrame(
            {"holiday_probability": [weights.get(day, 0.0) for day in civil_dates(X.index)]},
            index=X.index,
        )

    def scenario_features(self, index):
        days = civil_dates(index)
        return tuple(
            (
                scenario.weight,
                pd.DataFrame(
                    {"holiday_probability": (days == scenario.day).astype(float)}, index=index
                ),
            )
            for scenario in self.scenarios()
        )

    @classmethod
    def get_test_params(cls, parameter_set="default"):
        return [{}, {"estimated": "2024-04-10", "cutoff": "2024-04-01"}]


class ScenarioForecaster:
    """Fit an sktime forecaster and combine its conditional scenario distributions."""

    def __init__(self, forecaster):
        self.forecaster = forecaster

    def fit(self, y, X=None, fh=None):
        self.model_ = self.forecaster.clone().fit(y, X=X, fh=fh)
        return self

    def predict_proba(self, fh, scenarios):
        components = []
        weights = []
        for weight, features in scenarios:
            if not np.isfinite(weight) or weight <= 0:
                raise ValueError("Scenario weights must be finite and positive")
            components.append(self.model_.predict_proba(fh=fh, X=features, marginal=True))
            weights.append(weight)
        if not components:
            raise ValueError("At least one scenario is required")
        return Mixture(components, weights=np.asarray(weights) / sum(weights), indep_rows=False)


def normal_mixture(means, scales, weights, index, columns):
    """Combine independently estimated Gaussian scenario forecasts."""
    if not (len(means) == len(scales) == len(weights)) or not len(weights):
        raise ValueError("Each scenario needs a mean, scale and weight")
    weights = np.asarray(weights, dtype=float)
    if not np.isfinite(weights).all() or (weights <= 0).any():
        raise ValueError("Weights must be positive and finite")
    components = [
        Normal(mu=mean, sigma=scale, index=index, columns=columns)
        for mean, scale in zip(means, scales, strict=True)
    ]
    return Mixture(components, weights=weights / weights.sum(), indep_rows=False)
