"""SRV-LIFE-017: deterministic empirical calibration; no model/network I/O."""
from collections import defaultdict
from dataclasses import dataclass
from enum import Enum
from math import isfinite


@dataclass(frozen=True)
class Cohort:
    language: str
    task_class: str
    revision: str

    def __post_init__(self):
        if self.language not in ("ru", "es"):
            raise ValueError("language must be ru or es")
        for value in (self.task_class, self.revision):
            if type(value) is not str or not value.strip() or len(value) > 160:
                raise ValueError("invalid cohort")


class Channel(Enum):
    EVIDENCE = "evidence"
    PLAN = "plan"


class ExecutionStatus(Enum):
    UNKNOWN = "UNKNOWN"
    PENDING = "PENDING"
    SUCCESS = "SUCCESS"
    ERROR = "ERROR"
    BLOCKED = "BLOCKED"


def _probability(value, *, optional=True):
    if optional and value is None:
        return None
    if type(value) not in (int, float) or not 0 <= value <= 1 or not isfinite(value):
        raise ValueError("probability must be finite and in [0,1]")
    return float(value)


@dataclass(frozen=True)
class Observation:
    sample_id: str
    cohort: Cohort
    channel: Channel
    raw_score: float | None
    outcome: bool

    def __post_init__(self):
        if type(self.sample_id) is not str or not self.sample_id.strip() or len(self.sample_id) > 200:
            raise ValueError("invalid sample ID")
        if not isinstance(self.cohort, Cohort) or not isinstance(self.channel, Channel):
            raise ValueError("invalid cohort or channel")
        if type(self.outcome) is not bool:
            raise ValueError("outcome must be measured and Boolean")
        _probability(self.raw_score)


@dataclass(frozen=True)
class Report:
    total: int
    answered: int
    coverage: float | None
    brier: float | None
    ece: float | None


class Calibrator:
    """Counts measured outcomes in coarse bins; no pooling across cohorts.

    Only pass evidence-derived estimates or plan forecasts, never model claims
    of confidence. Keep sample IDs content-addressed upstream to detect actual
    training/eval overlap, including paraphrased duplicates.
    """

    def __init__(self, training, *, bins=5, min_bin_count=20):
        if type(bins) is not int or not 2 <= bins <= 20:
            raise ValueError("bins must be in [2,20]")
        if type(min_bin_count) is not int or min_bin_count < 2:
            raise ValueError("min_bin_count must be >= 2")
        self.bins = bins
        self.min_bin_count = min_bin_count
        counts = defaultdict(lambda: [0, 0])
        seen = set()
        for row in training:
            identity = (row.sample_id, row.channel)
            if identity in seen:
                raise ValueError("duplicate training sample/channel")
            seen.add(identity)
            if row.raw_score is not None:
                bucket = counts[(row.cohort, row.channel, self._bin(row.raw_score))]
                bucket[0] += 1
                bucket[1] += row.outcome
        self._training_ids = frozenset(sample_id for sample_id, _ in seen)
        self._counts = {key: tuple(value) for key, value in counts.items()}

    def _bin(self, score):
        return min(self.bins - 1, int(score * self.bins))

    def predict(self, cohort, channel, raw_score):
        if not isinstance(cohort, Cohort) or not isinstance(channel, Channel):
            raise ValueError("invalid cohort or channel")
        raw_score = _probability(raw_score)
        if raw_score is None:
            return None
        n, positives = self._counts.get((cohort, channel, self._bin(raw_score)), (0, 0))
        return positives / n if n >= self.min_bin_count else None

    def assess(self, cohort, *, evidence_score=None, plan_score=None, observed_execution=None):
        """Execution status must come from an independently checked receipt."""
        if observed_execution is None:
            observed_execution = ExecutionStatus.UNKNOWN
        if not isinstance(observed_execution, ExecutionStatus):
            raise ValueError("execution needs a typed independent observation")
        return {
            "evidence_confidence": self.predict(cohort, Channel.EVIDENCE, evidence_score),
            "plan_success_probability": self.predict(cohort, Channel.PLAN, plan_score),
            "execution_status": observed_execution.value,
        }

    def evaluate(self, holdout, cohort, channel, *, minimum_confidence=0):
        """Selective metrics: all labeled rows in the cohort count for coverage."""
        minimum_confidence = _probability(minimum_confidence, optional=False)
        if not isinstance(cohort, Cohort) or not isinstance(channel, Channel):
            raise ValueError("invalid cohort or channel")
        total = answered = 0
        squared_error = 0.0
        reliability = defaultdict(lambda: [0, 0.0, 0])
        seen = set()
        for row in holdout:
            if row.sample_id in self._training_ids:
                raise ValueError("training/holdout overlap")
            identity = (row.sample_id, row.channel)
            if identity in seen:
                raise ValueError("duplicate holdout sample/channel")
            seen.add(identity)
            if row.cohort != cohort or row.channel != channel:
                continue
            total += 1
            prediction = self.predict(cohort, channel, row.raw_score)
            if prediction is None or prediction < minimum_confidence:
                continue
            answered += 1
            squared_error += (prediction - row.outcome) ** 2
            bucket = reliability[self._bin(prediction)]
            bucket[0] += 1
            bucket[1] += prediction
            bucket[2] += row.outcome
        coverage = answered / total if total else None
        return Report(
            total, answered, coverage,
            squared_error / answered if answered else None,
            sum(abs(forecast - positives) for _, forecast, positives in reliability.values()) / answered
            if answered else None,
        )
