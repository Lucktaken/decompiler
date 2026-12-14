"""Run the nested comparisons, static explanations, and transfer checks."""

import argparse
import json
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.model_selection import GroupKFold
from threadpoolctl import threadpool_limits

from features.extract import schema
from label.audit import CELL
from .fit import BASELINE_COLUMNS, BASELINES, FAMILIES, SEED, tune
from .metrics import model_stats, summarize

IDENTITY = ["row_id", "record", "repo", "body_hash", "tool", "level", "stripped", "target_c", "result",
            "raw_status", "fold_function"]


def fold_index(index, overlap):
    records = index[["record", "repo", "body_hash", "split"]].drop_duplicates().sort_values("record").copy()
    records["fold_function"] = -1
    records["fold_repository"] = -1
    dev = records[records.split == "test_real"]
    for fold, (_, held) in enumerate(GroupKFold(5).split(dev, groups=dev.body_hash)):
        records.loc[dev.index[held], "fold_function"] = fold
    many_repos = dev.repo.value_counts().loc[lambda x: x >= 5].index
    multi = dev[dev.repo.isin(many_repos)]
    if len(many_repos) >= 5:
        for fold, (_, held) in enumerate(GroupKFold(5).split(multi, groups=multi.repo)):
            records.loc[multi.index[held], "fold_repository"] = fold
    records["final_ok"] = (records.split == "valid_real") & ~records.record.isin({row["record"] for row in overlap})
    return records


def splits(frame, include_final=True):
    dev = frame[frame.split == "test_real"]
    for fold in range(5):
        train, held = dev[dev.fold_function != fold], dev[dev.fold_function == fold]
        if len(held):
            yield "function", fold, train, held
        held = dev[dev.fold_repository == fold]
        # Exact duplicates across repositories are also removed from training.
        train = dev[(dev.fold_repository != fold) & ~dev.body_hash.isin(held.body_hash)]
        if len(held):
            yield "repository", fold, train, held
    last = frame[frame.final_ok]
    if include_final and len(last):
        yield "final", 0, dev, last


def design(split, train, held):
    if train.body_hash.isin(held.body_hash).any():
        raise ValueError(f"duplicate function body crossed {split} split")
    if split in {"repository", "final"} and train.repo.isin(held.repo).any():
        raise ValueError(f"repository crossed {split} split")


def evaluate(name, target, split, fold, train, held, cols, inner=None, groups=None, fixed=None):
    design(split, train, held)
    columns = BASELINE_COLUMNS.get(name, cols)
    x = train[columns].to_numpy(dtype=float)
    y = train.raw_y.to_numpy(dtype=int)
    model = tune(x, y, train.body_hash.to_numpy() if groups is None else groups, name, inner, fixed=fixed)
    raw, p, pred = model.prediction(held[columns].to_numpy(dtype=float))
    out = held[IDENTITY].copy()
    out = out.assign(y=held.raw_y.astype(int), p=p, raw_p=raw, pred=pred,
                     score=np.full(len(held), .5) if model.prior else raw, threshold=model.cut,
                     target=target, split=split, fold=fold, model=name,
                     calibration=model.calibration.method)
    selection = {"target": target, "split": split, "fold": fold, "model": name,
                 "training_rows": len(train), "held_rows": len(held), "parameters": model.params,
                 "calibration": model.calibration.method, "classification_threshold": model.cut}
    return out, selection, model


def jobs(items, function, workers, label):
    result = []
    now = time.monotonic()
    with ThreadPoolExecutor(max_workers=workers) as pool:
        tasks = [pool.submit(function, item) for item in items]
        for i, task in enumerate(as_completed(tasks), 1):
            result.append(task.result())
            if i == len(tasks) or i % 10 == 0:
                print(f"{label}: {i}/{len(tasks)} ({time.monotonic()-now:.1f}s)", flush=True)
    return result


def compare(full, columns, workers, final=False):
    tasks = []
    for name, frame in (("raw", full), ("semantic", full[full.raw_compilable])):
        for split, fold, train, held in splits(frame, include_final=final):
            if final != (split == "final"):
                continue
            if split == "repository":
                inner_groups = train.repo.to_numpy()
                inner = []
                for inside, validate in GroupKFold(3).split(train, groups=inner_groups):
                    duplicate = train.iloc[inside].body_hash.isin(train.iloc[validate].body_hash)
                    inner.append((inside[~duplicate.to_numpy()], validate))
            else:
                inner, inner_groups = None, None
            tasks.extend((m, name, split, fold, train, held, columns, inner, inner_groups) for m in (*FAMILIES, *BASELINES))

    def fit_job(task):
        predictions, selection, fitted = evaluate(*task)
        if selection["split"] != "function" or selection["target"] != "raw" or selection["model"] not in FAMILIES:
            fitted = None
        return predictions, selection, fitted

    return jobs(tasks, fit_job, workers, "untouched test fits" if final else "nested development fits")


def macro_repository(predictions):
    rows = []
    for (target, model), frame in predictions[predictions.split == "repository"].groupby(["target", "model"]):
        within = []
        for _, group in frame.groupby("repo"):
            if group.y.nunique() == 2:
                within.append([roc_auc_score(group.y, group.score), average_precision_score(group.y, group.score)])
        if within:
            means = np.mean(within, axis=0)
            rows.append({"target": target, "model": model, "roc_auc_macro": means[0], "pr_auc_macro": means[1],
                         "mixed_class_repositories": len(within), "evaluated_repositories": frame.repo.nunique()})
    return pd.DataFrame(rows)


def point(predictions, name):
    metrics, _ = model_stats(predictions, bootstrap=0)
    return {"analysis": name, **{k: metrics[k] for k in ("n", "positive", "roc_auc", "pr_auc", "f1", "brier")}}


def within_tool(predictions, nbootstrap):
    keys = ["target", "split", "tool", "model"]
    return pd.DataFrame(
        {**dict(zip(keys, cell)), **model_stats(group, nbootstrap)[0]}
        for cell, group in predictions.groupby(keys, sort=True)
    )


def permuted_scores(fit, x, groups, fold, strata=None):
    """Shuffle each group's features together, optionally within each setting."""
    rows_by_stratum = [np.arange(len(x))] if strata is None else strata
    for group, columns in groups.items():
        for repeat in range(10):
            rng = np.random.default_rng(SEED + 100*fold + repeat)
            shuffled = x.copy()
            for rows in rows_by_stratum:
                shuffled[np.ix_(rows, columns)] = x[np.ix_(rng.permutation(rows), columns)]
            yield group, repeat, fit.prediction(shuffled)[0]


def explain(full, all_labeled, features, winner, fitted, workers):
    columns = list(features)
    blocks = {block: [name for name, spec in features.items() if spec["block"] == block]
              for block in ("asm", "cfg", "c", "halstead", "ratio", "meta")}
    clean = full[full.split == "test_real"]
    folds = [task for task in splits(clean, False) if task[0] == "function"]
    block_columns = {block: [columns.index(name) for name in names] for block, names in blocks.items()}
    rows = []
    for _, fold, _, held in folds:
        fit = fitted[fold]
        x, y = held[columns].to_numpy(dtype=float), held.raw_y.to_numpy(dtype=int)
        base = fit.prediction(x)[0]
        auc, ap = roc_auc_score(y, base), average_precision_score(y, base)
        for block, repeat, score in permuted_scores(fit, x, block_columns, fold):
            rows.append({"block": block, "fold": fold, "repeat": repeat, "n": len(y),
                         "roc_auc_loss": auc-roc_auc_score(y, score),
                         "pr_auc_loss": ap-average_precision_score(y, score)})
    importance = pd.DataFrame(rows)

    dependent = {"asm": {"ratio_branch_instruction"}, "cfg": {"ratio_indirect_call", "ratio_cyclomatic_instruction"},
                 "c": {"ratio_goto_line", "ratio_undefined_line"}}
    ablated = {f"without_{block}": [name for name in columns if name not in names and name not in dependent.get(block, set())]
               for block, names in blocks.items()}
    ablated.update(assembly_only=blocks["asm"]+blocks["cfg"], decompiler_only=blocks["c"]+blocks["halstead"])
    # Use the full model's outer-training-selected settings in its matched
    # ablation. Refit preprocessing, coefficients/trees, and calibration.
    tasks = [(name, winner, "raw", "function", fold, train, held, cols, None, None, fitted[fold].params)
             for name, cols in ablated.items() for _, fold, train, held in folds]
    results = jobs(tasks, lambda t: (t[0], evaluate(*t[1:])[0]), workers, "feature ablations")
    ablation = [point(pd.concat([p for key, p in results if key == name]), name) for name in ablated]

    transfers = []
    all_dev = all_labeled[all_labeled.split == "test_real"]
    acols = [name for name in columns if name != "meta_o3"]
    tcols = [name for name, f in features.items() if f["scope"] == "agnostic" and name != "meta_retdec"]
    recipes = [
        ("O0_to_O3", clean, clean.level.eq("O0"), clean.level.eq("O3"), acols),
        ("O3_to_O3", clean, clean.level.eq("O3"), clean.level.eq("O3"), acols),
        ("Ghidra_to_RetDec", all_dev, all_dev.tool.eq("ghidra"), all_dev.tool.eq("retdec"), tcols),
        ("RetDec_to_RetDec", all_dev, all_dev.tool.eq("retdec"), all_dev.tool.eq("retdec"), tcols),
    ]
    for name, frame, training, testing, cols in recipes:
        for fold in range(5):
            train, held = frame[training & (frame.fold_function != fold)], frame[testing & (frame.fold_function == fold)]
            if len(train) and len(held):
                transfers.append((name, winner, "raw", "function", fold, train, held, cols))
    result = jobs(transfers, lambda t: (t[0], evaluate(*t[1:])[0]), workers, "level and tool transfer")
    transfer = [point(pd.concat([p for key, p in result if key == name]), name)
                for name in dict.fromkeys(n for n, _ in result)]
    return importance, pd.DataFrame(ablation), pd.DataFrame(transfer)


def load(run):
    features = pd.read_parquet(run / "features.parquet")
    with (run / "split_overlap.json").open() as stream:
        overlapping = json.load(stream)
    index = pd.read_csv(run / "index.csv")
    folds = fold_index(index, overlapping)
    return evaluation_frames(features, folds, run / "label_audit.json")


def evaluation_frames(features, folds, audit_path):
    with audit_path.open() as stream:
        audit = json.load(stream)
    order = ["record", "level", "stripped", "tool"]
    features = features.sort_values(order).reset_index(drop=True).reset_index(names="row_id")
    features = features.merge(folds.drop(columns=["body_hash", "repo", "split"]), on="record", validate="many_to_one")
    if audit["target"] != "binary_pass":
        raise ValueError("fewer than two cells met the binary target gate; use a revised target protocol")
    cells = pd.DataFrame(audit["headline_cells"])[CELL]
    return features, features.merge(cells, on=CELL, how="inner", validate="many_to_one"), folds


def select_winner(predictions):
    primary = predictions[(predictions.target == "raw") & (predictions.split == "function")
                          & predictions.model.isin(FAMILIES)]
    scores = [(average_precision_score(part.y, part.score), roc_auc_score(part.y, part.score), name)
              for name, part in primary.groupby("model")]
    return sorted(scores, key=lambda row: (-row[0], -row[1], row[2]))[0][2]


def comparison_tables(predictions, directory, nbootstrap):
    table, deltas = summarize(predictions, nbootstrap)
    table.to_csv(directory / "comparison.csv", index=False)
    deltas.to_csv(directory / "paired_differences.csv", index=False)
    macro_repository(predictions).to_csv(directory / "repository_macro.csv", index=False)
    within_tool(predictions, nbootstrap).to_csv(directory / "within_tool.csv", index=False)
    return table


def fit_comparison(headline, directory, columns, nbootstrap, workers):
    """Train the same nested comparison from either raw-cache or evidence inputs."""
    directory.mkdir(parents=True, exist_ok=True)
    with threadpool_limits(limits=1):
        results = compare(headline, columns, workers)
        winner = select_winner(pd.concat([row[0] for row in results]))
        (directory / "winner.json").write_text(json.dumps({"model": winner, "criterion": "development function-grouped AP on raw scores",
                                                           "seed": SEED, "bootstrap": nbootstrap}, indent=2) + "\n")
        print(f"Function-grouped AP selected {winner}; opening the clean final split", flush=True)
        results.extend(compare(headline, columns, workers, final=True))
        predictions = pd.concat([row[0] for row in results]).sort_values(["target", "split", "model", "row_id"])
        predictions.to_parquet(directory / "predictions.parquet", index=False)
        table = comparison_tables(predictions, directory, nbootstrap)
        selections = sorted([row[1] for row in results], key=lambda r: (r["target"], r["split"], r["model"], r["fold"]))
        (directory / "selections.json").write_text(json.dumps(selections, indent=2) + "\n")
        fitted = {row[1]["fold"]: row[2] for row in results if row[1]["model"] == winner and row[2] is not None}
    return table, predictions, winner, fitted


def run_experiments(run, nbootstrap, workers):
    from .policy import evaluate_policies

    directory = run / "results"
    all_labeled, headline, folds = load(run)
    folds.to_csv(run / "folds.csv", index=False)
    features = schema()
    table, predictions, winner, fitted = fit_comparison(headline, directory, list(features), nbootstrap, workers)
    with threadpool_limits(limits=1):
        print("Evaluating held-out policies and explanations", flush=True)
        evaluate_policies(run, predictions, all_labeled, winner, list(features), nbootstrap, workers)
        permutation, ablation, transfer = explain(headline, all_labeled, features, winner, fitted, workers)
        permutation.to_csv(directory / "permutation.csv", index=False)
        base = table[(table.target == "raw") & (table.split == "function") & (table.model == winner)].iloc[0]
        ablation["delta_roc_auc"] = ablation.roc_auc - base.roc_auc
        ablation["delta_pr_auc"] = ablation.pr_auc - base.pr_auc
        ablation.to_csv(directory / "ablation.csv", index=False)
        transfer.to_csv(directory / "transfer.csv", index=False)
    print(table.to_string(index=False, columns=["target", "split", "model", "n", "positive", "roc_auc", "pr_auc"]), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", type=Path, default=Path("runs/full"))
    parser.add_argument("--bootstrap", type=int, default=1000)
    parser.add_argument("--jobs", type=int, default=10)
    args = parser.parse_args()
    run_experiments(args.run_dir, args.bootstrap, args.jobs)


if __name__ == "__main__":
    main()
