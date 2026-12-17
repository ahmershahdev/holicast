from datetime import date

import pandas as pd
import pytest
from hypothesis import given, settings
from hypothesis import strategies as st
from skpro.distributions import Normal

from holicast import BridgeDays, HolidayDistance, MarketClosure, RamadanPhase, UncertainHoliday
from holicast.calendars import CalendarDate, observations_as_of
from holicast.uncertainty import DateRevision, ScenarioForecaster, date_scenarios, normal_mixture


def frame(start, periods=24, freq="D", tz=None):
    return pd.DataFrame({"load": 0}, index=pd.date_range(start, periods=periods, freq=freq, tz=tz))


@pytest.mark.parametrize(
    "transformer",
    [HolidayDistance(), BridgeDays(), RamadanPhase(), MarketClosure(), UncertainHoliday()],
)
def test_schema_horizon(transformer):
    train = frame("2024-01-01")
    future = frame("2024-12-24")
    transformer.fit(train)
    assert list(transformer.transform(train)) == list(transformer.transform(future))
    assert transformer.transform(future).index.equals(future.index)


def test_hourly_local_dates():
    X = frame("2024-12-25", 24, "h", "America/New_York")
    result = HolidayDistance().fit_transform(X)
    assert result["holiday"].eq(1).all()
    assert result.index.equals(X.index)


@pytest.mark.parametrize(
    "transformer",
    [HolidayDistance(), BridgeDays(), RamadanPhase(), MarketClosure(), UncertainHoliday()],
)
def test_categorical_datetime_input(transformer):
    X = frame("2024-12-25", 4)
    X["category"] = pd.Categorical(["a", "b", "a", "b"])
    assert transformer.fit_transform(X).index.equals(X.index)


def test_market_shortened_session():
    result = MarketClosure().fit_transform(frame("2024-11-28", 4))
    assert result.iloc[0]["market_closed"] == 1
    assert result.iloc[1]["market_half_day"] == 1


def test_known_at():
    records = (
        CalendarDate(date(2025, 3, 30), "Eid", "estimated", date(2025, 3, 1)),
        CalendarDate(date(2025, 3, 31), "Eid", "confirmed", date(2025, 3, 30)),
    )
    assert observations_as_of(records, date(2025, 3, 20)) == records[:1]
    assert observations_as_of(records, date(2025, 3, 31)) == records[1:]


def test_bridge_uses_publication_cutoff():
    records = (
        CalendarDate(date(2024, 7, 4), "Event", "estimated", date(2024, 6, 1)),
        CalendarDate(date(2024, 7, 8), "Event", "confirmed", date(2024, 7, 5)),
    )
    X = frame("2024-07-05", periods=1)
    early = BridgeDays(records=records, cutoff=date(2024, 7, 3)).fit_transform(X)
    late = BridgeDays(records=records, cutoff=date(2024, 7, 6)).fit_transform(X)
    assert early.iloc[0, 0] == 1
    assert late.iloc[0, 0] == 0


def test_revision_history_counts_each_event_once():
    historical = date(2024, 4, 10)
    first = DateRevision(historical, historical, date(2024, 4, 9))
    revised = DateRevision(historical, date(2024, 4, 11), date(2024, 4, 10))
    estimated = date(2025, 3, 30)
    cutoff = date(2025, 3, 1)
    assert date_scenarios(estimated, cutoff, (first, revised)) == date_scenarios(
        estimated, cutoff, (revised,)
    )


def test_future_revision_excluded():
    estimate = date(2025, 3, 30)
    cutoff = date(2025, 3, 1)
    future = DateRevision(date(2024, 4, 10), date(2024, 4, 11), date(2025, 4, 1))
    assert date_scenarios(estimate, cutoff, (future,)) == date_scenarios(estimate, cutoff)
    confirmed = date_scenarios(
        estimate,
        date(2025, 3, 31),
        confirmed=date(2025, 3, 31),
        confirmation_date=date(2025, 3, 30),
    )
    assert len(confirmed) == 1 and confirmed[0].weight == 1


def test_scenario_mixture_variance():
    index = pd.RangeIndex(1)
    columns = ["load"]
    prior = normal_mixture([80, 100, 120], [5, 5, 5], [1, 1, 1], index, columns)
    confirmed = normal_mixture([100], [5], [1], index, columns)
    assert prior.mean().iloc[0, 0] == pytest.approx(100)
    assert prior.var().iloc[0, 0] > confirmed.var().iloc[0, 0]


def test_scenario_forecaster_combines_conditional_forecasts():
    class ConditionalForecaster:
        def clone(self):
            return ConditionalForecaster()

        def fit(self, y, X=None, fh=None):
            return self

        def predict_proba(self, fh, X=None, marginal=True):
            return Normal(mu=100 - 20 * X.to_numpy(), sigma=5, index=X.index, columns=["load"])

    index = pd.date_range("2025-03-29", periods=3)
    holiday = UncertainHoliday()
    wrapper = ScenarioForecaster(ConditionalForecaster()).fit(pd.Series([100]))
    distribution = wrapper.predict_proba(fh=[1, 2, 3], scenarios=holiday.scenario_features(index))
    assert distribution.mean()["load"].iloc[0] == pytest.approx(100 - 20 / 3)
    assert distribution.var()["load"].iloc[0] > 25


def test_ramadan_estimated_period():
    result = RamadanPhase().fit_transform(frame("2025-03-01", 31))
    assert result["ramadan_start"].sum() == 10
    assert result["ramadan_last_ten"].sum() == 10
    assert result["eid"].sum() == 1


@given(st.integers(min_value=1, max_value=31))
@settings(deadline=None)
def test_distance_bounds(window):
    result = HolidayDistance(window=window).fit_transform(frame("2024-12-01", 40))
    assert result[["days_since", "days_until"]].ge(0).all().all()
    assert result[["days_since", "days_until"]].le(window + 1).all().all()
    assert (result["holiday"] == (result["days_until"] == 0)).all()
