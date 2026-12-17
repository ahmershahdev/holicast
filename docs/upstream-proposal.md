---
description: A draft proposal for stable calendar feature schemas and point-in-time holiday features in sktime.
---

# Draft upstream proposal

HoliCast explores calendar features with a stable output schema and explicit publication cutoffs for uncertain holidays. A potential upstream contribution would be a regression test for feature schema stability across different forecast horizons, alongside a discussion of how existing holiday transformers can expose stable schemas.

The current implementation also provides distance and period features. These can remain independently usable until benchmarks establish the value of upstream integration. An upstream proposal should include a minimal reproducible example, estimator-check results and benchmark measurements.

Review this draft before submitting it upstream.
