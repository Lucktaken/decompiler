"""Vectorized paired, repository-clustered inference for held-out predictions."""

import numpy as np
import pandas as pd

from .fit import SEED

METRICS = ["roc_auc", "pr_auc", "f1", "balanced_accuracy", "brier", "ece"]


def ratio(a, b):
    return np.divide(a, b, out=np.full_like(a, np.nan, dtype=float), where=b != 0)


def interval(draws):
    valid = np.asarray(draws)[np.isfinite(draws)]
    return np.quantile(valid, [.025, .975]).tolist() if len(valid) else [None, None]


def repo_draws(repos, n=1000, seed=SEED):
    uniq, groups = np.unique(np.asarray(repos), return_inverse=True)
    draws = np.random.default_rng(seed).multinomial(len(uniq), np.full(len(uniq), 1/len(uniq)), size=n)
    return groups, draws


def all_metrics(y, score, p, pred, weights):
    order = np.argsort(-score, kind="stable")
    cuts = np.flatnonzero(np.r_[score[order][1:] != score[order][:-1], True])
    score_weight = weights[:, order]
    t = np.cumsum(score_weight * y[order], axis=1)[:, cuts]
    f = np.cumsum(score_weight, axis=1)[:, cuts] - t
    sum_pos, sum_neg = t[:, -1], f[:, -1]
    dt = np.diff(t, axis=1, prepend=0)
    df = np.diff(f, axis=1, prepend=0)
    auc = ratio(np.sum(df * (2*t-dt), axis=1), 2*sum_pos*sum_neg)
    ap = ratio(np.sum(dt * np.nan_to_num(ratio(t, t+f)), axis=1), sum_pos)
    tp = weights @ (y * pred)
    fp = weights @ ((1-y) * pred)
    f1 = np.nan_to_num(ratio(2 * tp, sum_pos + tp + fp))
    balanced = .5 * (ratio(tp, sum_pos) + ratio(sum_neg-fp, sum_neg))
    brier = ratio(weights @ ((p-y)**2), sum_pos+sum_neg)
    bins = np.minimum((10*p).astype(int), 9)
    # Weight the reliability gap by the total mass of each fixed-width bin.
    ece = ratio(np.sum(np.abs(np.column_stack([weights @ ((p-y)*(bins == b)) for b in range(10)])), axis=1),
                sum_pos+sum_neg)
    return np.column_stack((auc, ap, f1, balanced, brier, ece))


def model_stats(group, bootstrap=1000, seed=SEED):
    group = group.sort_values("row_id")
    ids, draws = repo_draws(group.repo, bootstrap, seed=seed)
    y, p, pred, score = (group[name].to_numpy() for name in ("y", "p", "pred", "score"))
    point = all_metrics(y, score, p, pred, np.ones((1, len(y))))[0]
    if bootstrap:
        values = np.vstack([all_metrics(y, score, p, pred, chunk[:, ids].astype(float))
                            for chunk in np.array_split(draws, max(1, (bootstrap+63)//64))])
    else:
        values = np.empty((0, len(METRICS)))
    row = {"n": len(y), "positive": int(y.sum()), "functions": group.record.nunique(), "repositories": group.repo.nunique()}
    for i, key in enumerate(METRICS):
        row[key] = float(point[i])
        row[f"{key}_lo"], row[f"{key}_hi"] = interval(values[:, i])
    return row, values


def reliability(frame, column):
    bins = np.minimum((10*frame[column]).astype(int), 9)
    return (frame.assign(bin=bins).groupby("bin").agg(n=("y", "size"), mean_probability=(column, "mean"),
                                                       observed=("y", "mean")).reset_index())


def coverage(frame, percent, nsamples):
    # Resolve a probability tie without referring to any label.
    ordered = frame.sort_values(["p", "row_id"], ascending=[False, True])
    y = ordered.y.to_numpy()
    group_ids, draws = repo_draws(ordered.repo, nsamples)

    def apply(w):
        totals = np.cumsum(w)
        count = np.ceil(percent*totals[-1])
        position = np.searchsorted(totals, count)
        below = totals[position-1] if position else 0
        passed = np.dot(w[:position], y[:position]) + (count-below)*y[position]
        return passed/count, np.dot(w, y)/totals[-1]

    point, base = apply(np.ones(len(y), dtype=int))
    distributions = np.array([apply(draw[group_ids]) for draw in draws]) if nsamples else np.empty((0, 2))
    return {"coverage": percent, "n": len(y), "accepted": int(np.ceil(percent*len(y))), "pass_rate": point,
            "base_rate": base, "gain": point-base, "ci": interval(distributions[:, 0]),
            "gain_ci": interval(distributions[:, 0]-distributions[:, 1])}


def summarize(frame, nbootstrap):
    rows, samples = [], {}
    for keys, part in frame.groupby(["target", "split", "model"], sort=True):
        metrics, draws = model_stats(part, nbootstrap)
        rows.append(dict(zip(("target", "split", "model"), keys), **metrics))
        samples[keys] = (part.sort_values("row_id").row_id.to_numpy(), metrics, draws)
    differences = []
    for (target, split, name), (ids, metric, draws) in samples.items():
        if name in {"prior", "level"}:
            continue
        for baseline in ("prior", "level"):
            ref_ids, ref_m, ref_draws = samples[target, split, baseline]
            if not np.array_equal(ids, ref_ids):
                raise ValueError("paired observations differ between estimators")
            result = {"target": target, "split": split, "model": name, "baseline": baseline}
            for i, key in enumerate(METRICS):
                result[key] = metric[key] - ref_m[key]
                result[f"{key}_lo"], result[f"{key}_hi"] = interval(draws[:, i]-ref_draws[:, i])
            differences.append(result)
    return pd.DataFrame(rows), pd.DataFrame(differences)
