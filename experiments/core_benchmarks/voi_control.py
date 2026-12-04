"""Offline one-observation value-of-information simulator, independent of NOX.

The hidden state and action are binary, correct choice pays 1, incorrect 0. A channel of
known symmetric reliability r returns one observation of the state. Bayes-optimal expected
accuracy after seeing it is the sum of the larger joint probability over the two possible
observations. Choose the eligible source with the greatest improvement over acting now,
after subtracting its cost (in units of correct decisions). Costs are synthetic.
The module models neither hunger/fatigue nor human preferences. All decisions are shadow
suggestions. There are no external connections, owner notifications, background jobs or
changes to NOX. See README.md next to this file.
"""
import argparse
import json
import math
import random
import sys
from collections import defaultdict
from statistics import mean

COST = {"answer": 0.0, "probe": .05, "ask": .12, "wait": .07}
CHANNELS = ("probe", "ask", "wait")
# P(state=True), real reliabilities of (probe, ask, wait), short deadline.
CASES = {
    "learnable": (.5, (.86, .78, .59), False),
    "noise": (.5, (.50, .92, .53), False),
    "scheduled": (.5, (.59, .75, .93), False),
    "already_known": (.96, (.80, .85, .54), False),
    "deadline_learnable": (.5, (.86, .96, .93), True),
    "deadline_known": (.96, (.66, .86, .94), True),
}


def number(value, name, upper=None):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"{name} must be finite numeric data")
    if value < 0 or (upper is not None and value > upper):
        raise ValueError(f"{name} outside valid range")
    return value


def accuracy_after(p, r):
    return max(p*r, (1-p)*(1-r)) + max(p*(1-r), (1-p)*r)


def posterior_answer(p, r, observed):
    if observed:
        return p*r >= (1-p)*(1-r)
    return p*(1-r) >= (1-p)*r


def feasible_values(prior, rates, available, costs):
    values = {"answer": max(prior, 1-prior)}
    for name in available:
        if name != "answer":
            values[name] = accuracy_after(prior, rates[name]) - costs[name]
    return values


def shadow_suggestion(request):
    """Use caller-supplied consent and history snapshot. This function never contacts a source."""
    p = number(request["prior"], "prior", 1)
    deadline = number(request["time_left_s"], "time_left_s")
    available = ["answer"]
    excluded = {}
    rates, costs = {}, {}
    key = request.get("question_key")
    history = request.get("already_asked", [])
    if not isinstance(history, list) or not all(isinstance(s, str) for s in history):
        raise ValueError("already_asked must be an array of keys")
    for name, channel in request["channels"].items():
        if name not in CHANNELS:
            raise ValueError(f"unknown channel {name}")
        r = number(channel["reliability"], "reliability", 1)
        cost = number(channel["cost"], "cost")
        latency = number(channel["eta_s"], "eta_s")
        if channel.get("available") is not True:
            excluded[name] = "unavailable"
        elif latency > deadline:
            excluded[name] = "misses_deadline"
        elif name == "ask" and not (isinstance(key, str) and key and
                request.get("owner_present") is True and request.get("owner_ask_allowed") is True):
            excluded[name] = "owner_question_not_authorized_here"
        elif name == "ask" and key in history:
            excluded[name] = "duplicate_owner_question"
        else:
            rates[name], costs[name] = r, cost
            available.append(name)
    values = feasible_values(p, rates, available, costs)
    # answer wins ties by construction; a local or scheduled signal wins a tie with asking.
    tie_order = {"answer": 3, "wait": 2, "probe": 1, "ask": 0}
    best = max(values, key=lambda name: (values[name], tie_order[name]))
    return {"shadow_action":best, "question_key":key if best=="ask" else None,
            "current_accuracy":values["answer"],
            "net_gain":{a:round(v-values["answer"],6) for a,v in values.items()},
            "excluded":excluded, "sent":False}


def simulate(seed=932, calibration=120, count=400, cost_factor=1.0, channel_mode="usual"):
    if channel_mode not in {"usual","known_zero_information","unannounced_channel_collapse"}:
        raise ValueError("unknown channel scenario")
    fit = random.Random(seed)
    test = random.Random(seed+1)
    shuffle = random.Random(seed+2)
    groups = defaultdict(list)
    plans = {}
    costs = {name: price*cost_factor for name, price in COST.items()}
    for name, (prior, truth_rates, deadline) in CASES.items():
        rates = {}
        for channel, true_rate in zip(CHANNELS, truth_rates):
            hits = sum(fit.random()<true_rate for _ in range(calibration))
            rates[channel] = max(.5, (hits+1)/(calibration+2))
        if channel_mode == "known_zero_information":
            rates = dict.fromkeys(CHANNELS,.5)
        available = ("answer","probe") if deadline else tuple(COST)
        values = feasible_values(prior, rates, available, costs)
        action = max(available, key=values.get)
        plans[name] = action
        observed_rates = truth_rates if channel_mode=="usual" else (.5,.5,.5)
        for _ in range(count):
            truth = test.random() < prior
            effect = {a:truth if test.random()<r else not truth for a,r in zip(CHANNELS,observed_rates)}
            outcomes = {"answer": int((prior>=.5)==truth)}
            for a in available:
                if a != "answer":
                    outcomes[a] = int(posterior_answer(prior,rates[a],effect[a])==truth)
            groups[available].append((action,outcomes))
    totals, scores, charges = defaultdict(list), defaultdict(list), defaultdict(list)
    for rows in groups.values():
        permuted = [action for action,_ in rows]
        shuffle.shuffle(permuted)
        for (selected,outcomes),control in zip(rows,permuted):
            for arm,action in (("decision_value",selected),("equal_cost_permutation",control),
                               ("answer_now","answer")):
                totals[arm].append(outcomes[action])
                scores[arm].append(outcomes[action]-costs[action])
                charges[arm].append(costs[action])
    arms = {arm:{"correct":sum(totals[arm]),"trials":len(totals[arm]),"mean_utility":round(mean(vals),4),
                 "sum_cost":round(sum(charges[arm]),3)} for arm,vals in scores.items()}
    assert arms["equal_cost_permutation"]["sum_cost"] == arms["decision_value"]["sum_cost"]
    return {"seed":seed,"calibration_per_channel_per_case":calibration,"plans":plans,"evaluation":arms}


def checks():
    normal = simulate()
    known_null = simulate(channel_mode="known_zero_information")
    drift = simulate(channel_mode="unannounced_channel_collapse")
    expensive = simulate(cost_factor=10)
    random_seeds = []
    for seed in range(930,950):
        v = simulate(seed)["evaluation"]
        random_seeds.append(v["decision_value"]["mean_utility"]-v["equal_cost_permutation"]["mean_utility"])
    assert set(known_null["plans"].values()) == set(expensive["plans"].values()) == {"answer"}
    assert drift["evaluation"]["decision_value"]["mean_utility"] < drift["evaluation"]["answer_now"]["mean_utility"]
    req = {"prior":.5,"time_left_s":60, "question_key":"atlas/current-color/rev2",
           "owner_present":True,"owner_ask_allowed":True,"already_asked":[],
           "channels":{"ask":{"reliability":.95,"cost":.1,"eta_s":30,"available":True}}}
    assert shadow_suggestion(req)["shadow_action"] == "ask"
    assert shadow_suggestion({**req,"already_asked":[req["question_key"]]})["shadow_action"] == "answer"
    assert shadow_suggestion({**req,"owner_present":False})["shadow_action"] == "answer"
    assert shadow_suggestion({**req,"time_left_s":10})["shadow_action"] == "answer"
    return {"usual":normal,"no_information":known_null,"unannounced_collapse":drift,"high_cost":expensive,
            "seeds_930_through_949":{"minimum_net_gain":round(min(random_seeds),5),
             "mean_net_gain":round(mean(random_seeds),5), "maximum_net_gain":round(max(random_seeds),5)},
            "owner_scope_controls_passed":4}


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--suggest",action="store_true",help="read one JSON snapshot from stdin")
    arg=parser.parse_args()
    try:
        report=shadow_suggestion(json.load(sys.stdin)) if arg.suggest else checks()
    except (KeyError,TypeError,ValueError) as error:
        parser.exit(2, str(error)+"\n")
    print(json.dumps(report,ensure_ascii=False,indent=2))
