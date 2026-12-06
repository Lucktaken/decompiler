"""Prepare the blinded reading packets and analyze real ratings when available."""

import argparse
import csv
import json
import random
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

from models.fit import SEED
from models.metrics import interval

DIMENSIONS = ["control_flow", "naming", "types", "trust"]
ANNOTATORS = ["A", "B", "C"]
OUTCOME_KEY = ["record", "tool", "level", "stripped"]
RUBRIC = """Team MAN readability study

Read each output as if you had to understand and independently validate it.
Give each dimension its own rating. You receive no labels or model scores.
Use only the output shown. Do not consult the original function or run tests.
Score 2 or 4 when your judgment falls between the stated anchors.

Dimension         1                              3                              5
Control flow      Hard to trace most paths       Main flow visible with effort  Paths and loops easy to follow
Naming            Names obscure roles            Most roles need inference      Roles clear from names and usage
Types             Widths or pointer roles opaque Some types inferable           Types and data shapes clear
Trust             Would redo analysis from zero  Would inspect specific parts    Can follow the logic confidently

Score apparent trust and clarity. Do not guess test outcomes.
Practice first. All three authors independently score the same ten practice
items, then discuss ratings to align these anchors. Submit the 120 main
ratings independently in the provided CSV, without discussing specific items.
If ordinal alpha is below 0.60, the coordinator can provide a 20-item subset
for a second independent round. Keep the original ratings for the audit.
"""


def write_packets(run, out):
    directory = run / "results"
    winner = json.loads((directory / "winner.json").read_text())["model"]
    pool = pd.read_parquet(directory / "predictions.parquet")
    frame = pool[(pool.target == "raw") & (pool.split == "function") & (pool.model == winner)
                 & (pool.tool == "ghidra") & (pool.level == "O0") & (~pool.stripped)].copy()
    frame = frame.sort_values(["p", "record"]).drop_duplicates("body_hash")
    if len(frame) < 130:
        raise ValueError(f"need at least 130 held-out outputs, found {len(frame)}")
    rng = random.Random(SEED)
    selected = []
    bins = np.array_split(np.arange(len(frame)), 4)
    for bin_n, positions in enumerate(bins, 1):
        for item in rng.sample(positions.tolist(), 30):
            selected.append((item, bin_n, False))
    used = {item for item, _, _ in selected}
    for item in rng.sample(sorted(set(range(len(frame))) - used), 10):
        selected.append((item, None, True))
    rng.shuffle(selected)
    out.mkdir(parents=True, exist_ok=True)
    key = pd.DataFrame([{**frame.iloc[position][[*OUTCOME_KEY, "p", "target_c", "fold"]].to_dict(),
                        "item": f"MAN-{i:03d}", "bin": bin_id, "practice": practice}
                       for i, (position, bin_id, practice) in enumerate(selected, 1)])
    key.to_csv(directory / "readability_key.csv", index=False)
    summary = {"eligible_outputs": len(frame), "selected": 120, "practice": 10, "expected_ratings": 360,
               "received_ratings": 0, "status": "awaiting three independent human ratings",
               "bins": [{"bin": i, "population": len(positions), "selected": 30,
                          "p_min": float(frame.iloc[positions[0]].p), "p_max": float(frame.iloc[positions[-1]].p)}
                         for i, positions in enumerate(bins, 1)]}
    (directory / "readability_design.json").write_text(json.dumps(summary, indent=2) + "\n")
    for annotator in ANNOTATORS:
        with ZipFile(out / f"readability_{annotator}.zip", "w", compression=ZIP_DEFLATED) as packet:
            packet.writestr("rubric.txt", RUBRIC)
            for practice, name in ((True, "practice"), (False, "main")):
                rows = key[key.practice == practice].sample(frac=1, random_state=SEED + ord(annotator) + practice)
                template = pd.DataFrame({"item": rows.item, **{d: "" for d in DIMENSIONS}})
                packet.writestr(f"{name}_ratings.csv", template.to_csv(index=False, quoting=csv.QUOTE_MINIMAL))
                collection = []
                for entry in rows.itertuples():
                    code = (run / entry.target_c).read_text(encoding="utf-8")
                    collection.append(f"========= {entry.item} =========\n{code}")
                packet.writestr(f"{name}_outputs.txt", "\n".join(collection))
    print(f"Three blinded packets created in {out}; answer key stays with the analysis files", flush=True)


def ratings(directory, allowed_ids):
    tables = []
    for name in ANNOTATORS:
        frame = pd.read_csv(directory / f"{name}.csv")
        if frame.item.duplicated().any() or set(frame.item) != set(allowed_ids):
            raise ValueError(f"{name}.csv does not match the required item IDs")
        if not frame[DIMENSIONS].isin(range(1, 6)).all().all():
            raise ValueError(f"{name}.csv needs one integer rating from 1 to 5 in each dimension")
        tables.append(frame[["item", *DIMENSIONS]].assign(annotator=name))
    return pd.concat(tables, ignore_index=True)


def ordinal_alpha(ratings_by_item):
    observed = np.zeros((5, 5))
    for row in ratings_by_item:
        counts = np.bincount(np.asarray(row, dtype=int), minlength=6)[1:]
        observed += (np.outer(counts, counts) - np.diag(counts))/(len(row)-1)
    marg = observed.sum(axis=0)
    mass = marg.sum()
    distances = np.zeros_like(observed)
    for a in range(5):
        for b in range(a+1, 5):
            distances[a, b] = distances[b, a] = (marg[a:b+1].sum() - (marg[a]+marg[b])/2)**2
    expected = ((np.outer(marg, marg) - np.diag(marg))/(mass-1))
    total = (expected*distances).sum()
    return float(1 - (observed*distances).sum()/total) if total else None


def alphas(frame):
    return {d: ordinal_alpha(frame.pivot(index="item", columns="annotator", values=d).to_numpy()) for d in DIMENSIONS}


def scoring_key(run, key):
    # The original packets sampled only unstripped Ghidra -O0 output.
    fields = OUTCOME_KEY[1:]
    if not set(fields).intersection(key.columns):
        key = key.assign(tool="ghidra", level="O0", stripped=False)
    labels = pd.read_parquet(run / "labels.parquet", columns=[*OUTCOME_KEY, "raw_y"])
    merged = key.merge(labels, on=OUTCOME_KEY, how="left", validate="one_to_one")
    if not merged.raw_y.isin([0, 1]).all():
        raise ValueError("each readability item must have an observed raw label for its exact output")
    return merged.assign(predicted_failure=1-merged.p, observed_failure=1-merged.raw_y)


def rank_correlation(x, y):
    if np.unique(x).size < 2 or np.unique(y).size < 2:
        return None
    return float(spearmanr(x, y).statistic)


def correlate(failure, means, raters, repeats):
    def by_rating(x, ratings):
        return rank_correlation(np.repeat(x, ratings.shape[1]), ratings.ravel())

    bootstrap = [by_rating(failure[sample], raters[sample]) for sample in repeats]
    return {
        "spearman_collapsed": rank_correlation(failure, means),
        "spearman_by_rating": by_rating(failure, raters),
        "function_cluster_ci": interval([score for score in bootstrap if score is not None]),
    }


def report(run, received, adjudicated=None):
    directory = run / "results"
    key = pd.read_csv(directory / "readability_key.csv")
    main = scoring_key(run, key[~key.practice])
    frame = ratings(received, main.item)
    alpha = alphas(frame)
    outcomes = ["predicted_failure", "observed_failure"]
    rows = frame.merge(main[["item", *outcomes]], on="item", validate="many_to_one")
    rows["readability"] = rows[DIMENSIONS].mean(axis=1)
    collapsed = rows.groupby("item", sort=True).agg(
        predicted_failure=("predicted_failure", "first"), observed_failure=("observed_failure", "first"),
        readability=("readability", "mean"))
    raters = rows.pivot(index="item", columns="annotator", values="readability").loc[collapsed.index].to_numpy()
    repeats = np.random.default_rng(SEED).integers(len(collapsed), size=(1000, len(collapsed)))
    outcome = {"n_items": len(collapsed), "received_ratings": len(frame), "ordinal_alpha": alpha,
               "correlations": {column: correlate(collapsed[column].to_numpy(), collapsed.readability.to_numpy(),
                                                  raters, repeats) for column in outcomes},
               "bias": "The annotators are the project's three authors."}
    below = [d for d, value in alpha.items() if value is not None and value < .6]
    if below:
        subset = main.sample(n=20, random_state=SEED).item.tolist()
        (directory / "adjudication_ids.json").write_text(json.dumps(subset, indent=2) + "\n")
        outcome["adjudication"] = {"dimensions": below, "requested_items": 20, "status": "awaiting second round"}
        if adjudicated:
            round_two = ratings(adjudicated, subset)
            outcome["adjudication"].update(status="second round complete", ordinal_alpha=alphas(round_two),
                                             original_subset_alpha=alphas(frame[frame.item.isin(subset)]))
    collapsed.to_csv(directory / "readability_scatter.csv")
    (directory / "readability_results.json").write_text(json.dumps(outcome, indent=2) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", type=Path, default=Path("runs/full"))
    parser.add_argument("--out", type=Path, help="destination for three blind packets")
    parser.add_argument("--ratings", type=Path, help="directory containing completed A.csv, B.csv, and C.csv")
    parser.add_argument("--adjudicated", type=Path)
    args = parser.parse_args()
    if args.ratings:
        report(args.run_dir, args.ratings, args.adjudicated)
    else:
        write_packets(args.run_dir, args.out or args.run_dir / "blind_packets")


if __name__ == "__main__":
    main()
