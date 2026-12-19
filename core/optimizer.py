from itertools import combinations

from .model import ITEMS, simulate, validate


def eligible(h):
    conditions = {
        "Loose door": h["door"] == "Loose",
        "Drafty window": h["window"] > 0 and h["draft"] != "Low",
        "Single glazing": h["window"] > 0 and h["glazing"] == "Single",
        "Any window": h["window"] > 0,
        "Unfinished insulation": h["insulation"] != "Full",
    }
    return [i for i, item in enumerate(ITEMS) if conditions[item["condition"]]]


def plans(h, outdoor):
    validate(h, outdoor)
    choices = eligible(h)
    for n in range(len(choices) + 1):
        for ids in combinations(choices, n):
            # Film and seals assume competing frame attachment space.
            if {"Window seals", "Window film"}.issubset(ITEMS[i]["name"] for i in ids):
                continue
            if sum(ITEMS[i]["cost"] for i in ids) > h["budget"]:
                continue
            yield simulate(h, outdoor, ids)


def solve(h, outdoor):
    rows = list(plans(h, outdoor))
    base = rows[0]
    best = min(rows, key=lambda r: (r["cdh"], r["cost"]))
    chosen = set()
    for i in sorted(eligible(h), key=lambda i: ITEMS[i]["cost"]):
        if any(set(row["ids"]) == chosen | {i} for row in rows):
            chosen.add(i)
    greedy = next(row for row in rows if set(row["ids"]) == chosen)
    sensitivity = [
        [scale, *[simulate(h, outdoor, r["ids"], scale)["cdh"] for r in (base, best)]]
        for scale in (0.8, 1.0, 1.2)
    ]
    return dict(
        base=base,
        best=best,
        greedy=greedy,
        sensitivity=sensitivity,
        alternatives=[[r["ids"], r["cost"], r["cdh"]] for r in rows],
    )


def allocate(homes, outdoor, budget):
    """Multiple-choice knapsack. Retain the best assignment for each exact spend."""
    if type(budget) != int or not 0 <= budget <= 100000:
        raise ValueError("Invalid pool.")
    states = {0: (0, [])}
    for h in homes:
        choices = list(plans(dict(h, budget=budget), outdoor))
        next_states = {}
        for spend, (gain, path) in states.items():
            for r in choices:
                cost = spend + r["cost"]
                benefit = choices[0]["cdh"] - r["cdh"]
                if cost <= budget and gain + benefit > next_states.get(cost, (-1,))[0]:
                    next_states[cost] = (gain + benefit, path + [(r, benefit)])
        states = next_states
    cost = min(states, key=lambda c: (-states[c][0], c))
    return cost, *states[cost]
