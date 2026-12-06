"""Group-aware model selection and probability/threshold estimation."""

from dataclasses import dataclass

import numpy as np
from scipy.special import expit
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import precision_recall_curve
from sklearn.model_selection import GridSearchCV, GroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

SEED = 670
FAMILIES = ("logistic", "svm", "forest", "hist")
BASELINE_COLUMNS = {
    "level": ["meta_o3"],
    "size": ["cfg_instructions"],
    "tool": ["meta_retdec"],
}
BASELINES = ("prior", *BASELINE_COLUMNS)


def setup(name):
    if name == "logistic" or name in BASELINE_COLUMNS:
        clf = LogisticRegression(max_iter=1000, random_state=SEED)
        return (make_pipeline(SimpleImputer(strategy="median", keep_empty_features=True), StandardScaler(), clf),
                {"logisticregression__C": [.1, 1., 10.]} if name == "logistic" else {})
    if name == "svm":
        return (make_pipeline(SimpleImputer(strategy="median", keep_empty_features=True), StandardScaler(),
                              SVC(cache_size=350, random_state=SEED)),
                {"svc__C": [.3, 3., 15.], "svc__gamma": ["scale", .012]})
    if name == "forest":
        return (make_pipeline(SimpleImputer(strategy="median", keep_empty_features=True),
                              RandomForestClassifier(min_samples_leaf=3, n_jobs=1, random_state=SEED)),
                {"randomforestclassifier__max_depth": [8, None],
                 "randomforestclassifier__n_estimators": [96, 192]})
    if name == "hist":
        return (make_pipeline(SimpleImputer(strategy="median", keep_empty_features=True),
                              HistGradientBoostingClassifier(max_iter=140, early_stopping=False, random_state=SEED)),
                {"histgradientboostingclassifier__max_depth": [3, 7],
                 "histgradientboostingclassifier__learning_rate": [.05, .12]})
    if name == "prior":
        return DummyClassifier(strategy="prior"), {}
    raise ValueError(f"unknown model: {name}")


def uncalibrated(model, x):
    if hasattr(model, "predict_proba"):
        pos = np.flatnonzero(model.classes_ == 1)
        return model.predict_proba(x)[:, pos[0]] if len(pos) else np.zeros(len(x))
    return expit(model.decision_function(x))


def threshold(y, p):
    precision, recall, cut = precision_recall_curve(y, p)
    if not len(cut):
        return .5
    f1 = 2 * precision[:-1] * recall[:-1] / np.maximum(precision[:-1] + recall[:-1], 1e-20)
    choices = np.flatnonzero(np.isclose(f1, f1.max()))
    return float(cut[choices[np.argmin(np.abs(cut[choices] - .5))]])


@dataclass
class Calibration:
    method: str
    model: object = None

    def predict(self, p):
        if self.method == "isotonic":
            return self.model.predict(p)
        if self.method == "platt":
            return self.model.predict_proba(p.reshape(-1, 1))[:, 1]
        return p


def calibrate(raw, y, enabled):
    if not enabled or len(np.unique(y)) != 2 or len(np.unique(raw)) < 2:
        return Calibration("identity")
    if min(np.bincount(y)) >= 30 and len(np.unique(raw)) >= 12:
        return Calibration("isotonic", IsotonicRegression(out_of_bounds="clip").fit(raw, y))
    return Calibration("platt", LogisticRegression(C=1e3).fit(raw.reshape(-1, 1), y))


@dataclass
class Fit:
    model: object
    calibration: Calibration
    cut: float
    params: dict
    inner_p: np.ndarray
    prior: bool = False

    def prediction(self, x):
        raw = uncalibrated(self.model, x)
        p = self.calibration.predict(raw)
        return raw, p, (p >= self.cut).astype(int)


def tune(x, y, groups, name, fold_plan=None, fixed=None):
    if name == "prior" or len(np.unique(y)) == 1:
        model = DummyClassifier(strategy="prior").fit(x, y)
        return Fit(model, Calibration("identity"), .5, {}, np.full(len(y), y.mean()), True)

    folds = (list(GroupKFold(n_splits=3).split(x, y, groups)) if fold_plan is None else fold_plan)
    if any(len(np.unique(y[train])) != 2 for train, _ in folds):
        # This can only occur on very small or degenerate qualifying samples.
        model = DummyClassifier(strategy="prior").fit(x, y)
        return Fit(model, Calibration("identity"), .5, {}, np.full(len(y), y.mean()), True)
    estimator, grid = setup(name)
    if fixed is not None:
        model, params = estimator.set_params(**fixed).fit(x, y), fixed
    elif grid:
        search = GridSearchCV(estimator, grid, scoring="average_precision", cv=folds,
                              n_jobs=1, refit=True, error_score="raise")
        search.fit(x, y)
        model, params = search.best_estimator_, search.best_params_
    else:
        model, params = estimator.fit(x, y), {}
    oof = np.zeros(len(y))
    for train, held in folds:
        inner, _ = setup(name)
        inner.set_params(**params).fit(x[train], y[train])
        oof[held] = uncalibrated(inner, x[held])
    calibration = calibrate(oof, y, name not in BASELINES)
    inner_p = oof.copy()
    for train, held in folds:
        inside = calibrate(oof[train], y[train], name not in BASELINES)
        inner_p[held] = inside.predict(oof[held])
    return Fit(model, calibration, threshold(y, calibration.predict(oof)), params,
               inner_p)
