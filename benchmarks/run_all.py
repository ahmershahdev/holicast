"""Reproduce the complete benchmark suite and its figure files."""

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

from benchmarks.calibration import calibration, rolling_coverage
from benchmarks.eid_revisions import revision_table
from benchmarks.run import backtest, demo_data, germany_data, turkey_data, write_results


def plot_metrics(metrics, path, units):
    plt.rcParams["svg.hashsalt"] = "holicast"
    means = metrics["mean"].unstack().reindex(columns=["holiday", "near_holiday", "normal"])
    figure, axis = plt.subplots(figsize=(9, 5), layout="constrained")
    means.T.plot.bar(ax=axis, color=["#173d31", "#92a88c", "#b7b3a1", "#d6f276"], rot=0)
    axis.set_ylabel(f"Mean absolute error ({units})")
    axis.set_xlabel("Date category")
    axis.legend(title="Model", frameon=False)
    axis.spines[["top", "right"]].set_visible(False)
    figure.savefig(path, format="svg", metadata={"Date": None})
    plt.close(figure)
    path.write_text(
        "\n".join(line.rstrip() for line in path.read_text(encoding="utf-8").splitlines()) + "\n",
        encoding="utf-8",
    )


def main():
    plt.switch_backend("Agg")
    base = Path("results")
    datasets = [
        ("demo", demo_data, "synthetic units"),
        ("germany", lambda: germany_data(Path("data/opsd-2020-10-06.csv")), "MW"),
        ("turkey", lambda: turkey_data(Path("data/turkey-v1.csv")), "reported units"),
    ]
    for name, load, units in datasets:
        series, calendar = load()
        output = base / name
        predictions = backtest(series, calendar)
        metrics = write_results(predictions, output)
        rolling_coverage(predictions).to_csv(output / "coverage.csv")
        plot_metrics(metrics, output / "mae.svg", units)
        print(f"{name}\n{metrics.to_string()}")
    pd.DataFrame([calibration()]).to_csv(base / "calibration.csv", index=False)
    revision_table().to_csv(base / "eid_revisions.csv", index=False)


if __name__ == "__main__":
    main()
