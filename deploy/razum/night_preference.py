"""Learn interface preferences from explicit owner ratings, using disjoint linear UCB.

choose(features, ratings) scores three layouts. Inputs are fractions (0..1):
workload is occupied capacity, progress is completed work, and event_density
is recent change activity. Missing values are neutral. All three are centered.
ratings are JSON objects with id (the published design ID), style, features
(the original snapshot), and rating (an integer from 1 to 5). A new complete
row for the same id can change the score only; {"id":"…","rating":null} retracts
it. Inputs without a rating never count as feedback. Invalid rows raise ValueError.
The returned parameters describe a separate four-weight linear model for each
style; parameter hashes identify equivalent fitted models, not individual users.
"""
import hashlib
import json
import math


STYLES = ("overview", "focus", "timeline")
FEATURES = ("workload", "progress", "event_density")
PRIOR = {
    "version": 1,
    "features": ["intercept", *FEATURES],
    "input": "centered_fractions",
    "rating_scale": "reward=(rating-3)/2",
    "precision": 2.0,
    "observation_precision": 1.0,
    "exploration": 0.12,
    "mean": {
        "overview": [0.05, -0.12, -0.06, -0.12],
        "focus": [0.0, 0.21, -0.08, -0.08],
        "timeline": [0.0, -0.02, 0.10, 0.23],
    },
}


def _hash(value):
    data = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(data.encode("utf-8")).hexdigest()


PRIOR_SHA256 = _hash(PRIOR)


def _vector(features):
    if not isinstance(features, dict):
        raise ValueError("features must be a dict")
    if set(features).difference(FEATURES):
        raise ValueError("unknown feature name")
    x = [1.0]
    for name in FEATURES:
        value = features.get(name)
        if value is None:
            value = 0.5
        if type(value) not in (int, float) or not 0 <= value <= 1:
            raise ValueError(f"{name} must be a fraction in [0, 1]")
        x.append(2.0 * value - 1.0)
    return x


def _reviews(rows):
    active = {}
    designs = {}
    for row in rows:
        if not isinstance(row, dict) or not isinstance(row.get("id"), str) or not row["id"].strip():
            raise ValueError("each rating needs a design id")
        if "rating" not in row:
            raise ValueError("missing rating")
        score = row["rating"]
        if score is None:
            active.pop(row["id"], None)
            continue
        if type(score) is not int or not 1 <= score <= 5 or row.get("style") not in STYLES:
            raise ValueError("invalid rating or style")
        snapshot = (row["style"], _vector(row.get("features")))
        if designs.setdefault(row["id"], snapshot) != snapshot:
            raise ValueError("a design's displayed style and feature snapshot cannot change")
        active[row["id"]] = (*snapshot, (score - 3) / 2.0)
    return [active[key] for key in sorted(active)]


def _cholesky(matrix):
    """The prior makes every fitted precision matrix positive definite."""
    n = len(matrix)
    lower = [[0.0] * n for _ in range(n)]
    for i in range(n):
        for j in range(i + 1):
            residual = matrix[i][j] - sum(lower[i][k] * lower[j][k] for k in range(j))
            lower[i][j] = math.sqrt(residual) if i == j else residual / lower[j][j]
    return lower


def _forward(lower, rhs):
    result = []
    for i, value in enumerate(rhs):
        result.append((value - sum(lower[i][j] * result[j] for j in range(i))) / lower[i][i])
    return result


def _fit(style, rows, x):
    prior = PRIOR["precision"]
    scale = PRIOR["observation_precision"]
    mean = PRIOR["mean"][style]
    n = len(mean)
    precision = [[prior if i == j else 0.0 for j in range(n)] for i in range(n)]
    rhs = [prior * value for value in mean]
    count = 0
    for rated_style, snapshot, reward in rows:
        if rated_style != style:
            continue
        count += 1
        for i, a in enumerate(snapshot):
            rhs[i] += scale * a * reward
            for j, b in enumerate(snapshot):
                precision[i][j] += scale * a * b

    lower = _cholesky(precision)
    z = _forward(lower, rhs)
    weights = [0.0] * n
    for i in reversed(range(n)):
        weights[i] = (z[i] - sum(lower[j][i] * weights[j] for j in range(i + 1, n))) / lower[i][i]
    # sqrt(x^T (A^-1) x) is parameter uncertainty in reward units, not a calibrated win probability.
    uncertainty = math.sqrt(sum(v * v for v in _forward(lower, x)))
    reward = sum(a * b for a, b in zip(weights, x))
    prediction = {
        "expected_rating": round(min(5.0, max(1.0, 3 + 2 * reward)), 6),
        "uncertainty": round(uncertainty, 6),
        "score": round(reward + PRIOR["exploration"] * uncertainty, 9),
        "n": count,
    }
    # Store the full sufficient statistics so a receipt identifies both estimates and uncertainty.
    params = {"weights": weights, "precision": precision, "weighted_rewards": rhs, "n": count}
    return prediction, params


def choose(features, ratings=()):
    """Fit to effective reviews and rank one design; ties use the public STYLES order."""
    x = _vector(features)
    rows = _reviews(ratings)
    predictions, parameters = {}, {}
    for style in STYLES:
        predictions[style], parameters[style] = _fit(style, rows, x)
    return {
        "style": max(STYLES, key=lambda style: predictions[style]["score"]),
        "predictions": predictions,
        "feature_order": PRIOR["features"].copy(),
        "parameters": parameters,
        "ratings_used": len(rows),
        "prior_sha256": PRIOR_SHA256,
        "model_sha256": _hash({"prior_sha256": PRIOR_SHA256, "parameters": parameters}),
    }


def update(features, ratings, review):
    """Return auditable decisions and parameters before and after one explicit review; performs no I/O."""
    rows = list(ratings)
    before = choose(features, rows)
    after = choose(features, [*rows, review])
    return {"before": before, "after": after, "changed": before["model_sha256"] != after["model_sha256"]}
