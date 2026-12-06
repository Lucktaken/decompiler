"""Evaluate accepting and routing decisions using held-out probabilities."""

import json
import re

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupKFold

from label.audit import CELL
from .fit import tune
from .metrics import coverage, interval, reliability, repo_draws

PAIR = ["record", "repo", "level", "stripped"]
TOOLS = ["ghidra", "retdec"]
MARGINS = [-.2, -.1, -.05, 0., .025, .05, .1, .2, .4, 1.]


def pairs(tool_frames):
    return tool_frames[0].merge(tool_frames[1], on=PAIR, validate="one_to_one", suffixes=("_g", "_r"))


def router_fold(frame, fold, model, columns):
    train = frame[frame.fold_function != fold]
    held = frame[frame.fold_function == fold]
    if not all(set(part.tool) == set(TOOLS) for part in (train, held)):
        return pd.DataFrame()
    if train.body_hash.isin(held.body_hash).any():
        raise ValueError("function body crossed the router evaluation split")
    groups = train[["body_hash"]].drop_duplicates()
    inner_map = {}
    for k, (_, inner_test) in enumerate(GroupKFold(3).split(groups, groups=groups.body_hash)):
        inner_map.update({body: k for body in groups.iloc[inner_test].body_hash})
    train_results, test_results = [], []
    for tool in TOOLS:
        train_tool, held_tool = train[train.tool == tool], held[held.tool == tool]
        folds = train_tool.body_hash.map(inner_map).to_numpy()
        inner = [(np.flatnonzero(folds != k), np.flatnonzero(folds == k)) for k in range(3)]
        x, y = train_tool[columns].to_numpy(dtype=float), train_tool.raw_y.to_numpy(dtype=int)
        fit = tune(x, y, train_tool.body_hash.to_numpy(), model, inner)
        train_results.append(train_tool[PAIR].assign(p=fit.inner_p, y=y))
        raw, p, _ = fit.prediction(held_tool[columns].to_numpy(dtype=float))
        test_results.append(held_tool[PAIR].assign(raw_p=raw, p=p, y=held_tool.raw_y.astype(int)))
    train_pairs, test = pairs(train_results), pairs(test_results)
    if train_pairs.empty or test.empty:
        return pd.DataFrame()
    train_gain = train_pairs.p_r - train_pairs.p_g
    ranked = []
    for margin in MARGINS:
        chosen = np.where(train_gain > margin, train_pairs.y_r, train_pairs.y_g)
        ranked.append((chosen.mean(), -abs(margin), margin))
    margin = max(ranked)[2]
    prefer_retdec = bool(train_pairs.y_r.mean() > train_pairs.y_g.mean())
    switched = test.p_r - test.p_g > margin
    return test.assign(router=np.where(switched, test.y_r, test.y_g),
                       fixed=test.y_r if prefer_retdec else test.y_g,
                       fixed_tool="retdec" if prefer_retdec else "ghidra",
                       oracle=np.maximum(test.y_g, test.y_r), switched=switched,
                       margin=margin, fold=fold, margin_training_pairs=len(train_pairs))


def router_stats(frame, nbootstrap):
    scores = frame[["y_g", "y_r", "fixed", "router", "oracle"]].to_numpy()
    point = scores.mean(axis=0)
    groups, draws = repo_draws(frame.repo, nbootstrap)
    clustered = np.zeros((len(np.unique(groups)), scores.shape[1]))
    np.add.at(clustered, groups, scores)
    samples = (draws @ clustered) / (draws @ np.bincount(groups))[:, None]
    metrics = dict(zip(["ghidra", "retdec", "fixed", "router", "oracle"], (float(v) for v in point)))
    metrics.update({f"{key}_ci": interval(samples[:, n]) for n, key in enumerate(list(metrics))})
    gain, gap = point[3]-point[2], point[4]-point[2]
    gain_samples, gaps = samples[:, 3]-samples[:, 2], samples[:, 4]-samples[:, 2]
    share = np.divide(gain_samples, gaps, out=np.full_like(gaps, np.nan), where=gaps > 0)
    metrics.update(n=len(frame), functions=frame.record.nunique(), repositories=frame.repo.nunique(),
                   gain=float(gain), oracle_gap=float(gap), share_closed=float(gain/gap) if gap > 0 else None,
                   gain_ci=interval(gain_samples), oracle_gap_ci=interval(gaps), share_closed_ci=interval(share),
                   share_defined_draws=int(np.isfinite(share).sum()),
                   switches=int(frame.switched.sum()), g_only=int(((frame.y_g == 1) & (frame.y_r == 0)).sum()),
                   r_only=int(((frame.y_g == 0) & (frame.y_r == 1)).sum()),
                   g_switch_beneficial=int((frame.switched & (frame.y_r > frame.y_g)).sum()),
                   g_switch_harmful=int((frame.switched & (frame.y_r < frame.y_g)).sum()))
    for tag in ("g", "r"):
        y, p = frame[f"y_{tag}"], frame[f"p_{tag}"]
        metrics[f"{tag}_brier"] = float(((y-p)**2).mean())
        raw = frame.get(f"raw_p_{tag}")
        metrics[f"{tag}_auc"] = float(roc_auc_score(y, raw)) if raw is not None and y.nunique() == 2 else None
        metrics[f"{tag}_mean_probability"] = float(p.mean())
    return metrics


def case_studies(run, dev):
    rows = []
    for name, wanted in [("false_positive", dev[(dev.y == 0) & (dev.pred == 1)].sort_values("p", ascending=False)),
                         ("false_negative", dev[(dev.y == 1) & (dev.pred == 0)].sort_values("p"))]:
        for row in wanted.drop_duplicates("record").head(5).itertuples():
            artifact = json.loads((run / row.result).read_text())["variants"]["raw"]
            bad = next(((i, x) for i, x in enumerate(artifact["cases"]) if x["status"] != "pass"), None)
            code = (run / row.target_c).read_text(encoding="utf-8")
            excerpt = next((line.strip() for line in code.splitlines() if re.match(r"^\s*(return\b|if\s*\(|for\s*\()", line)), "")
            message = artifact.get("detail", "").replace(str(run), "<run>").splitlines()[:1]
            rows.append({"case": name, "record": row.record, "tool": row.tool, "level": row.level,
                         "stripped": bool(row.stripped), "probability": row.p, "threshold": row.threshold,
                         "outcome": artifact["status"], "candidate_excerpt": excerpt[:136],
                         "test_case_index": bad[0] if bad else (0 if artifact["cases"] else None),
                         "test_status": bad[1]["status"] if bad else ("pass" if artifact["cases"] else "not_run"),
                         "mismatched_liveouts": bad[1].get("mismatches", []) if bad else [], "diagnostic": message})
    return rows


def evaluate_policies(run, predictions, all_labeled, winner, columns, nbootstrap, workers):
    from .experiment import jobs

    directory = run / "results"
    dev = predictions[(predictions.target == "raw") & (predictions.split == "function") & (predictions.model == winner)]
    reliability_table = pd.concat([reliability(dev, key).assign(probability=key) for key in ("raw_p", "p")])
    reliability_table.to_csv(directory / "reliability.csv", index=False)
    cov = []
    levels = np.linspace(.05, 1, 20).round(2)
    for cell, sample in dev.groupby(CELL, sort=True):
        for level in levels:
            ci = nbootstrap if level in {.5, .7, .9} else 0
            cov.append({**dict(zip(CELL, cell)), **coverage(sample, level, ci)})
    pd.DataFrame(cov).to_csv(directory / "coverage.csv", index=False)

    development = all_labeled[all_labeled.split == "test_real"]
    router = pd.concat(jobs(range(5), lambda fold: router_fold(development, fold, winner, columns),
                            min(workers, 5), "paired routing folds"), ignore_index=True)
    if not router.empty:
        router = router.sort_values(PAIR)
        router.to_parquet(directory / "router_pairs.parquet", index=False)
        summary = router_stats(router, nbootstrap)
        summary["margins"] = [dict(fold=int(i), margin=float(group.margin.iloc[0]), fixed_tool=group.fixed_tool.iloc[0],
                                   n_calibration=int(group.margin_training_pairs.iloc[0]), n_test=len(group))
                              for i, group in router.groupby("fold")]
        summary["cells"] = [{"level": lvl, "stripped": bool(strip), **router_stats(rows, nbootstrap)}
                            for (lvl, strip), rows in router.groupby(["level", "stripped"])]
    else:
        summary = {"n": 0, "status": "no paired labeled rows"}
    (directory / "router.json").write_text(json.dumps(summary, indent=2, allow_nan=False) + "\n")
    (directory / "case_studies.json").write_text(json.dumps(case_studies(run, dev), indent=2) + "\n")
