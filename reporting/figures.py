"""Create the figures used by the report and research poster."""

import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import PercentFormatter

INK = "#19334A"
TEAL = "#157B72"
OCHRE = "#D09341"
CORAL = "#AF5C51"
MUTED = "#61758B"
GRID = "#D9E2EB"
TOOL_COLOR = {"ghidra": TEAL, "retdec": OCHRE}
TOOL_NAMES = {"ghidra": "Ghidra", "retdec": "RetDec"}
BLOCK_NAMES = {"asm": "Instruction mix", "cfg": "CFG & size", "c": "Recovered C artifacts",
               "halstead": "Halstead measures", "ratio": "Cross-feature ratios", "meta": "Build metadata"}

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.labelcolor": INK,
                     "xtick.color": INK, "ytick.color": INK, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.spines.left": False, "axes.edgecolor": GRID,
                     "grid.color": GRID, "text.color": INK, "legend.frameon": False,
                     "axes.axisbelow": True, "savefig.facecolor": "white"})


def cell_label(tool, level, strip):
    return f"{TOOL_NAMES[tool]}, {level}, {'stripped' if strip else 'symbols'}"


def save(fig, directory, name):
    for extension in ("pdf", "png"):
        fig.savefig(directory / f"{name}.{extension}", dpi=380, bbox_inches="tight", pad_inches=.06)
    plt.close(fig)


def base_rates(run, directory):
    audit = json.loads((run / "label_audit.json").read_text())
    frame = pd.DataFrame([row for row in audit["cells"] if row["split"] == "test_real"])
    fig, ax = plt.subplots(figsize=(6.9, 2.65))
    y = np.arange(len(frame))
    ax.set_yticks(y, [cell_label(r.tool, r.level, r.stripped) for r in frame.itertuples()])
    start = np.zeros(len(frame))
    excluded = frame.attempted - frame.labeled
    for counts, color, name in [(frame["pass"], TEAL, "Pass"), (frame.compile_fail, OCHRE, "Compile failure"),
                                (frame.semantic_fail, CORAL, "Execution failure"), (excluded, GRID, "Excluded")]:
        fraction = counts/frame.attempted
        ax.barh(y, fraction, left=start, color=color, height=.67, label=name)
        start += fraction
    ax.invert_yaxis()
    ax.set_xlim(0, 1)
    ax.xaxis.set_major_formatter(PercentFormatter(1))
    ax.set_xlabel("Share of attempted development rows")
    ax.legend(ncol=4, loc="upper center", bbox_to_anchor=(.5, 1.2), columnspacing=1.3)
    save(fig, directory, "01_outcomes")


def calibration(result, directory):
    frame = pd.read_csv(result / "reliability.csv")
    fig, ax = plt.subplots(figsize=(4.7, 2.7))
    ax.plot([0, 1], [0, 1], "--", color=MUTED, lw=.8, label="Perfect reliability")
    for key, label, color, marker in [("raw_p", "Before calibration", OCHRE, "s"),
                                        ("p", "After calibration", TEAL, "o")]:
        binned = frame[frame.probability == key]
        ax.plot(binned.mean_probability, binned.observed, color=color, lw=1.6, label=label)
        ax.scatter(binned.mean_probability, binned.observed, s=15+40*binned.n/binned.n.max(),
                   color=color, marker=marker, edgecolor="white", linewidth=.5)
    ax.grid(alpha=.55)
    ax.set(xlim=(0, 1), ylim=(0, 1), xlabel="Mean predicted probability", ylabel="Observed pass rate")
    ax.xaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    ax.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    ax.legend(loc="upper left", fontsize=8)
    save(fig, directory, "02_calibration")


def risk_coverage(result, directory):
    frame = pd.read_csv(result / "coverage.csv").sort_values("coverage")
    fig, ax = plt.subplots(figsize=(6.1, 2.75))
    colors = [TEAL, "#4589A5", OCHRE, CORAL]
    settings = sorted(set(zip(frame.tool, frame.level)))
    color_map = dict(zip(settings, colors))
    for (tool, level, strip), group in frame.groupby(["tool", "level", "stripped"]):
        ax.plot(group.coverage, group.pass_rate, label=cell_label(tool, level, strip),
                color=color_map[(tool, level)], linestyle="--" if strip else "-", lw=1.5)
    ax.axvline(.7, color=MUTED, lw=.9, alpha=.75)
    ax.set_xlim(.05, 1)
    ax.set_ylim(0, 1.03)
    ax.grid(alpha=.6)
    ax.xaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    ax.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    ax.set(xlabel="Fraction selected for acceptance", ylabel="Pass rate among accepted")
    ax.legend(loc="upper center", bbox_to_anchor=(.5, -.32), ncol=3,
              prop={"size": 7.3}, columnspacing=.9)
    save(fig, directory, "03_coverage")


def permutation(result, directory):
    rows = pd.read_csv(result / "permutation.csv")
    folds = rows.groupby(["block", "fold"]).pr_auc_loss.mean().reset_index()
    frame = folds.groupby("block").pr_auc_loss.agg(["mean", "std"]).sort_values("mean")
    fig, ax = plt.subplots(figsize=(5.9, 2.6))
    ax.barh(frame.index.map(BLOCK_NAMES), frame["mean"], xerr=frame["std"], color=TEAL,
            height=.65, error_kw={"ecolor": INK, "elinewidth": 1, "capsize": 3})
    ax.axvline(0, color=MUTED, lw=.85)
    ax.grid(axis="x")
    ax.set_xlabel("Average precision lost after block permutation")
    save(fig, directory, "04_permutation")


def route(result, directory):
    summary = json.loads((result / "router.json").read_text())
    values = [summary[key] for key in ("retdec", "ghidra", "fixed", "router", "oracle")]
    low, high = np.array([summary[f"{key}_ci"] for key in ("retdec", "ghidra", "fixed", "router", "oracle")]).T
    fig, axes = plt.subplots(1, 2, figsize=(7.1, 2.5), gridspec_kw={"width_ratios": [1.3, 1]})
    dots, gain = axes
    labels = ["Always RetDec", "Always Ghidra", "Best fixed", "Router", "Oracle"]
    colors = [OCHRE, TEAL, MUTED, INK, "#3897B0"]
    for i, (label, value, color) in enumerate(zip(labels, values, colors)):
        dots.errorbar(value, i, xerr=[[max(0, value-low[i])], [max(0, high[i]-value)]], fmt="o",
                      color=color, markersize=5, capsize=3)
    dots.set_yticks(range(5), labels)
    dots.invert_yaxis()
    dots.set(xlim=(0, 1), xlabel="Pass rate")
    dots.xaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    dots.grid(axis="x")
    d = np.array([summary["gain"], summary["oracle_gap"]])*100
    limits = np.array([summary["gain_ci"], summary["oracle_gap_ci"]])*100
    gain.barh([0, 1], d, color=[INK, "#3897B0"], height=.46)
    for i, amount in enumerate(d):
        gain.errorbar(amount, i, xerr=[[max(0, amount-limits[i, 0])], [max(0, limits[i, 1]-amount)]],
                      color=INK, capsize=3, lw=1, fmt="none")
    gain.set_yticks([0, 1], ["Router gain", "Oracle gap"])
    gain.invert_yaxis()
    gain.axvline(0, color=MUTED, lw=.9)
    gain.grid(axis="x")
    gain.set_xlabel("Difference vs. fixed tool (pp)")
    fig.subplots_adjust(wspace=.55)
    save(fig, directory, "05_routing")


def readability(result, directory):
    ratings = result / "readability_scatter.csv"
    if not ratings.exists():
        return
    frame = pd.read_csv(ratings).rename(columns={"failure": "predicted_failure"})
    fig, ax = plt.subplots(figsize=(5.9, 2.4))
    ax.scatter(frame.predicted_failure, frame.readability, alpha=.48, color=TEAL, edgecolor="white", linewidth=.4)
    ax.set(xlim=(0, 1), ylim=(1, 5), xlabel="Predicted failure probability", ylabel="Mean human rating")
    ax.xaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    ax.grid(axis="x")
    save(fig, directory, "06_readability")


def instruction_subgroups(result, directory):
    source = result / "instruction_subgroups.csv"
    if not source.exists():
        return
    rows = pd.read_csv(source)
    folds = rows.groupby(["instruction_group", "fold"]).ap_loss.mean()
    frame = folds.groupby(level="instruction_group").agg(["mean", "std"]).sort_values("mean")
    fig, ax = plt.subplots(figsize=(6.4, 2.25))
    ax.barh(frame.index, frame["mean"], xerr=frame["std"], color=TEAL, height=.58,
            error_kw={"ecolor": INK, "elinewidth": 1, "capsize": 3})
    ax.axvline(0, color=MUTED, lw=.85)
    ax.grid(axis="x")
    ax.set_xlabel("Average precision lost after within-condition permutation")
    save(fig, directory, "07_instruction_subgroups")


def generate(run):
    result = run / "results"
    directory = result / "figures"
    directory.mkdir(exist_ok=True)
    base_rates(run, directory)
    calibration(result, directory)
    risk_coverage(result, directory)
    permutation(result, directory)
    route(result, directory)
    readability(result, directory)
    instruction_subgroups(result, directory)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", type=Path, default=Path("runs/full"))
    args = parser.parse_args()
    generate(args.run_dir)


if __name__ == "__main__":
    main()
