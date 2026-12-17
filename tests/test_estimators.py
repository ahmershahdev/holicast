import pytest
from sktime.utils.estimator_checks import check_estimator

from holicast import BridgeDays, HolidayDistance, MarketClosure, RamadanPhase, UncertainHoliday


@pytest.mark.parametrize(
    "estimator", [HolidayDistance, BridgeDays, RamadanPhase, MarketClosure, UncertainHoliday]
)
def test_sktime_estimator(estimator):
    exclusions = estimator.get_class_tag("tests:skip_by_name")
    failures = {
        name: str(result)
        for name, result in check_estimator(
            estimator, verbose=False, tests_to_exclude=exclusions
        ).items()
        if result != "PASSED"
    }
    assert not failures, failures
