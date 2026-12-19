import itertools
import math

import pytest
import requests

from aws_backend.lambda_function import handler
from core.model import HOMES, ITEMS, simulate, validate
from core.optimizer import allocate, plans, solve
from core.weather import DEMO, forecast

H = HOMES[0]


@pytest.mark.parametrize(
    "key,value",
    [
        ("length", 0),
        ("width", -2),
        ("height", float("nan")),
        ("budget", -1),
        ("people", True),
        ("city", ""),
        ("window", 80),
        ("initial", float("inf")),
    ],
)
def test_reject(key, value):
    with pytest.raises(ValueError):
        validate(dict(H, **{key: value}), DEMO)


def test_balance():
    validate(H, DEMO)
    assert simulate(dict(H, people=0), [19] * 12)["temps"] == [19] * 13
    a = simulate(H, DEMO)
    b = simulate(H, DEMO, [4])
    assert len(a["temps"]) == 13 and all(map(math.isfinite, a["temps"]))
    assert all(x < y for x, y in zip(a["temps"][1:], b["temps"][1:]))
    assert b["cdh"] < a["cdh"]
    assert simulate(dict(H, people=0, initial=10), [10] * 12)["cdh"] == 96


@pytest.mark.parametrize("budget", [0, 349, 850, 1500, 4200, 10000, 100000])
def test_exact(budget):
    h = dict(H, budget=budget)
    out = solve(h, DEMO)
    oracle = []
    for flags in itertools.product([0, 1], repeat=6):
        if flags[1] and flags[2]:
            continue
        ids = [i for i, f in enumerate(flags) if f]
        cost = sum(ITEMS[i]["cost"] for i in ids)
        if cost <= budget:
            oracle.append((simulate(h, DEMO, ids)["cdh"], cost))
    r = out["best"]
    assert (r["cdh"], r["cost"]) == min(oracle)
    assert r["cost"] <= budget and r["cdh"] <= out["greedy"]["cdh"]
    assert all(not {1, 2}.issubset(ids) for ids, _, _ in out["alternatives"])
    if budget == 0:
        assert r == out["base"]


def test_applicability():
    h = dict(H, window=0, door="Fitted", insulation="Full", budget=50000)
    assert len(list(plans(h, DEMO))) == 1
    assert solve(H, [25] * 12)["best"]["cost"] == 0


def test_api():
    assert handler(dict(home=H, outdoor=DEMO), None)["result"] == solve(H, DEMO)
    for bad in [
        None,
        {},
        dict(home=H, outdoor=[]),
        dict(home=H, outdoor=[None] * 12),
        dict(home=dict(H, city=[]), outdoor=DEMO),
    ]:
        assert handler(bad, None)["statusCode"] == 400


def test_fallback(monkeypatch):
    def fail(*args, **kwargs):
        raise requests.Timeout()

    monkeypatch.setattr(requests, "get", fail)
    w = forecast("Delhi", True)
    assert w["outdoor"] == DEMO and "unavailable" in w["source"]


def test_pool():
    assert allocate(HOMES, DEMO, 0)[:2] == (0, 0)
    cost, gain, path = allocate(HOMES, DEMO, 6000)
    assert cost == sum(r["cost"] for r, _ in path) <= 6000
    assert gain == pytest.approx(sum(v for _, v in path))
    choices = [list(plans(dict(h, budget=1500), DEMO)) for h in HOMES]
    assert allocate(HOMES, DEMO, 1500)[1] == pytest.approx(
        max(
            sum(c[0]["cdh"] - r["cdh"] for c, r in zip(choices, rows))
            for rows in itertools.product(*choices)
            if sum(r["cost"] for r in rows) <= 1500
        )
    )
