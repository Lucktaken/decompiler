from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from models import experiment, metrics


def test_fold_index_groups_duplicate_bodies_and_repositories():
    development = [
        {"record": f"dev_{repo}_{n}", "split": "test_real", "repo": f"repo_{repo}",
         "body_hash": "shared" if repo < 2 and n == 0 else f"body_{repo}_{n}"}
        for repo in range(5) for n in range(5)
    ]
    development.append({"record": "singleton", "split": "test_real", "repo": "solo", "body_hash": "solo_body"})
    final = [
        {"record": "valid_clean", "split": "valid_real", "repo": "new_repo", "body_hash": "new_body"},
        {"record": "valid_overlap", "split": "valid_real", "repo": "other_repo", "body_hash": "shared"},
    ]
    index = pd.DataFrame(development + final + development[:2])
    overlap = [{"record": "valid_overlap"}]
    folds = experiment.fold_index(index, overlap).set_index("record")
    reordered = experiment.fold_index(index.iloc[::-1], overlap).set_index("record")
    pd.testing.assert_frame_equal(folds, reordered)
    assert len(folds) == 28
    assert folds.loc["dev_0_0", "fold_function"] == folds.loc["dev_1_0", "fold_function"]
    repositories = folds[folds.fold_repository >= 0].groupby("repo").fold_repository
    assert len(repositories) == 5 and (repositories.nunique() == 1).all()
    assert set(folds.loc[folds.fold_repository >= 0, "fold_repository"]) == set(range(5))
    assert folds.loc["singleton", "fold_repository"] == -1
    assert folds.loc[folds.final_ok].index.tolist() == ["valid_clean"]

    frame = folds.reset_index()
    for split, _, train, held in experiment.splits(frame):
        experiment.design(split, train, held)


def test_coverage_prorates_the_boundary_row_and_breaks_score_ties(monkeypatch):
    frame = pd.DataFrame({
        "row_id": [40, 10, 50, 20],
        "p": [.4, .9, .1, .4],
        "y": [1, 1, 0, 0],
        "repo": ["b", "a", "c", "b"],
    })

    def draws(repos, n):
        assert n == 2
        assert list(repos) == ["a", "b", "b", "c"]
        return np.array([0, 1, 1, 2]), np.array([[1, 2, 0], [2, 0, 1]])

    monkeypatch.setattr(metrics, "repo_draws", draws)
    result = metrics.coverage(frame, .4, 2)
    assert result["accepted"] == 2
    assert result["pass_rate"] == .5
    assert result["gain"] == 0
    assert result["ci"] == pytest.approx(np.quantile([.5, 1.], [.025, .975]))
    assert result["gain_ci"] == pytest.approx(np.quantile([-.1, 1/3], [.025, .975]))


def test_evaluation_ranks_raw_scores_and_calibrates_probability_metrics(monkeypatch):
    train = pd.DataFrame({"body_hash": ["train_a", "train_b"], "feature": [1, 2], "raw_y": [0, 1]})
    held = pd.DataFrame({name: [None, None] for name in experiment.IDENTITY})
    held = held.assign(row_id=[1, 2], record=["x", "y"], body_hash=["held_x", "held_y"],
                       repo=["a", "b"], feature=[3, 4], raw_y=[0, 1])
    fit = SimpleNamespace(
        prior=False, cut=.5, calibration=SimpleNamespace(method="isotonic"), params={},
        prediction=lambda _: (np.array([.1, .9]), np.array([.4, .4]), np.array([0, 0])),
    )
    monkeypatch.setattr(experiment, "tune", lambda *args, **kwargs: fit)
    predictions, _, _ = experiment.evaluate("forest", "raw", "function", 0, train, held, ["feature"])
    result, _ = metrics.model_stats(predictions, bootstrap=0)
    assert predictions.score.tolist() == [.1, .9]
    assert predictions.p.tolist() == [.4, .4]
    assert result["roc_auc"] == result["pr_auc"] == 1.
    assert result["brier"] == pytest.approx(.26)
    assert result["ece"] == pytest.approx(.1)


def test_permutation_keeps_grouped_features_within_each_stratum():
    x = np.column_stack([np.arange(8), np.arange(8)*10, np.arange(8)+100])
    seen = []

    def predict(values):
        seen.append(values)
        return values[:, 0], np.zeros(len(values)), np.zeros(len(values))

    strata = [np.arange(4), np.arange(4, 8)]
    fit = SimpleNamespace(prediction=predict)
    scores = list(experiment.permuted_scores(fit, x, {"pair": [0, 1]}, fold=1, strata=strata))
    assert [repeat for name, repeat, _ in scores if name == "pair"] == list(range(10))
    assert any(not np.array_equal(values, x) for values in seen)
    for (_, _, raw), values in zip(scores, seen):
        np.testing.assert_array_equal(raw, values[:, 0])
        np.testing.assert_array_equal(values[:, 1], 10*values[:, 0])
        np.testing.assert_array_equal(values[:, 2], x[:, 2])
        for rows in strata:
            np.testing.assert_array_equal(np.sort(values[rows, 0]), x[rows, 0])
