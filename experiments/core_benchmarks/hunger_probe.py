"""Small independent simulation of intrinsic competence progress, using only stdlib."""
import argparse
import hashlib
import json
import math
import random
import statistics
from collections import Counter, defaultdict
from pathlib import Path

TOPICS = ("amber", "jade", "pearl")
KINDS = ("mastered", "noise", "learnable")
POLICIES = ("hunger", "rotation", "random", "error_only")
STARTS = 30
NIGHTS = 30
GROUPS = 12
PROBE = 48
EXAM = 256

def stream(*key):
    raw = json.dumps(key, separators=(",", ":")).encode()
    return random.Random(int.from_bytes(hashlib.sha256(raw).digest(), "big"))

class Environment:
    """Only the examiner knows topic types and stable hidden group exceptions."""
    def __init__(self, seed):
        self.seed = seed
        self.types = list(KINDS)
        stream(seed, "topic permutation").shuffle(self.types)
        self.exceptions = {t: stream(seed, t, "truth").sample(range(GROUPS), GROUPS // 2) for t in TOPICS}

    def sample(self, topic, stage, step, n):
        rng = stream(self.seed, topic, stage, step)
        kind = self.types[TOPICS.index(topic)]
        rows = []
        for _ in range(n):
            group, bit = rng.randrange(GROUPS), rng.randrange(2)
            target = bit
            if kind == "noise":
                target = rng.randrange(2)
            elif kind == "learnable":
                target ^= group in self.exceptions[topic]
            rows.append((group, bit, target))
        return rows

class Skill:
    """Majority evidence per group about a binary rule; tie defaults to the prior rule."""
    def __init__(self):
        self.votes = [0] * GROUPS

    def correct(self, rows):
        return sum((bit ^ (self.votes[group] > 0)) == label for group, bit, label in rows)

    def train(self, row):
        group, bit, label = row
        self.votes[group] += 1 if bit != label else -1

def decision(method, history, goal, costs, night, chooser):
    """No access to evaluator, seed, test outcomes, hidden topics or examples."""
    if method == "rotation":
        return TOPICS[night % len(TOPICS)], {}
    if method == "random":
        return chooser.choice(TOPICS), {}
    scores = {}
    for topic, records in history.items():
        # The initial diagnostic has no practice effect. All policies get it.
        latest = records[-1]["after"] / PROBE
        deficit = max(0.0, goal - latest)
        if method == "error_only":
            scores[topic] = deficit / costs[topic]
            continue
        actual_attempts = records[1:]
        recent = actual_attempts[-4:]
        gains = [(r["after"] - r["before"]) / PROBE for r in recent]
        gain = max(0.0, statistics.mean(gains)) if gains else 0.0
        # Selection heuristic for practicing a skill, with a small exploration allowance.
        scores[topic] = deficit * (gain + .015 + .04 / math.sqrt(1+len(actual_attempts))) / costs[topic]
    maximum = max(scores.values())
    return chooser.choice([t for t in TOPICS if scores[t] == maximum]), scores

class Trial:
    def __init__(self, seed, method):
        self.env = Environment(seed)
        self.skills = {t: Skill() for t in TOPICS}
        self.history = {}
        self.receipts = {}
        self.remaining = NIGHTS
        self.costs = dict.fromkeys(TOPICS, 1)
        self.method = method
        self.chooser = stream(seed, "scheduler")
        for t in TOPICS:
            n = self.skills[t].correct(self.env.sample(t, "initial diagnostic", 0, PROBE))
            self.history[t] = [{"before": n, "after": n}]

    def practice(self, event_id, topic):
        if event_id in self.receipts:
            old = self.receipts[event_id]
            if topic != old["topic"]:
                raise ValueError("conflicting event ID")
            return old
        if self.remaining < self.costs[topic]:
            raise ValueError("budget exhausted")
        ordinal = len(self.history[topic])
        exam = self.env.sample(topic, "fresh validation", ordinal, PROBE)
        lesson = self.env.sample(topic, "lesson", ordinal, 1)
        skill = self.skills[topic]
        before = skill.correct(exam)
        correct_lesson = skill.correct(lesson)
        skill.train(lesson[0])
        self.remaining -= self.costs[topic]
        r = {"event": event_id, "topic": topic, "ordinal": ordinal, "before": before,
             "after": skill.correct(exam), "lesson_pre_correct": correct_lesson,
             "remaining": self.remaining}
        self.receipts[event_id] = r
        self.history[topic].append(r)
        return r

    def run(self, seed):
        log = []
        for night in range(NIGHTS):
            topic, scores = decision(self.method, self.history, 1., self.costs, night, self.chooser)
            event_id = f"night-{night+1}"
            receipt = self.practice(event_id, topic)
            if night == 14:
                # Force a duplicate and a conflicting ID; compare full observable state.
                def state():
                    return repr((self.remaining,self.history,self.receipts,[s.votes[:] for s in self.skills.values()]))
                before = state()
                assert self.practice(event_id,topic) == receipt
                try:
                    self.practice(event_id,next(t for t in TOPICS if t != topic))
                except ValueError:
                    pass
                else:
                    raise AssertionError("conflicting ID passed")
                assert state() == before
            log.append({"seed":seed, "policy":self.method, **receipt, "scores":scores})
        assert self.remaining == 0 and len(self.receipts)==NIGHTS
        totals = {}
        for topic,kind in zip(TOPICS,self.env.types):
            # The same held-out exam for all policies and the initial prior; never sent to scheduler.
            exam = self.env.sample(topic, "final independent exam", 0, EXAM)
            totals[kind] = {"correct":self.skills[topic].correct(exam),"initial_correct":Skill().correct(exam),
                            "n":len(exam),"attempts":len(self.history[topic])-1}
        return totals,log

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("runs")/"hunger")
    directory = parser.parse_args().out
    directory.mkdir(parents=True, exist_ok=True)
    runs={p:[] for p in POLICIES}
    with (directory/"hunger_decisions.jsonl").open("w", encoding="utf-8", newline="\n") as log:
        for seed in range(STARTS):
            for policy in POLICIES:
                totals,rows=Trial(seed,policy).run(seed)
                runs[policy].append(totals)
                for row in rows:
                    log.write(json.dumps(row,separators=(",",":"))+"\n")
    stats={}
    for policy, records in runs.items():
        stats[policy]={}
        for kind in KINDS:
            total = Counter()
            for r in records:
                total.update(r[kind])
            stats[policy][kind] = {**total,"accuracy":total["correct"]/total["n"],"initial_accuracy":total["initial_correct"]/total["n"]}
        stats[policy]["overall_correct"]=sum(stats[policy][k]["correct"] for k in KINDS)
        stats[policy]["overall_accuracy"]=stats[policy]["overall_correct"]/(len(KINDS)*EXAM*STARTS)
    intervals={}
    for other in POLICIES[1:]:
        comparisons=[]
        for seed in range(STARTS):
            v=runs["hunger"][seed]; w=runs[other][seed]
            comparisons.append((v["learnable"]["correct"]-w["learnable"]["correct"])/EXAM)
        rng=stream(other,"bootstrap")
        means=sorted(statistics.mean(rng.choices(comparisons,k=STARTS)) for _ in range(5000))
        intervals[other]={"mean_difference_on_learnable":statistics.mean(comparisons),
                          "paired_bootstrap_interval":[means[124],means[4874]],
                          "wins_ties_losses":[sum(x>0 for x in comparisons),sum(x==0 for x in comparisons),sum(x<0 for x in comparisons)]}
    result={"starts":STARTS,"nights":NIGHTS,"training_examples_per_attempt":1,"validation_examples_per_attempt":PROBE,
        "initial_diagnostic_examples_per_topic":PROBE,"independent_test_examples_per_start_per_topic":EXAM,
        "hidden_roles_shuffled_per_seed":True,"duplicate_and_collision_attempts_per_run":1,"stats":stats,"paired_comparisons":intervals,"per_start":runs}
    (directory/"hunger_result.json").write_text(json.dumps(result,indent=2)+"\n")
    journal = directory/"hunger_decisions.jsonl"
    summary = {k:v for k,v in result.items() if k != "per_start"}
    summary["journal"] = {"filename":journal.name,
                          "rows":len(POLICIES)*STARTS*NIGHTS,
                          "bytes":journal.stat().st_size,
                          "sha256":hashlib.sha256(journal.read_bytes()).hexdigest()}
    (directory/"hunger_summary.json").write_text(json.dumps(summary,indent=2)+"\n")
    print(json.dumps(summary,indent=2))
if __name__ == "__main__": main()
