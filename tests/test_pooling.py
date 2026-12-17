import pandas as pd

from holicast.pooling import partial_pool


def test_small_group_shrinks():
    data = pd.DataFrame(
        {"country": ["A", "B", "B", "B"], "holiday": ["Eid"] * 4, "effect": [20, 0, 0, 0]}
    )
    result = partial_pool(data)
    assert 5 < result.loc[("A", "Eid"), "pooled_effect"] < 20
    assert 0 < result.loc[("B", "Eid"), "pooled_effect"] < 5
