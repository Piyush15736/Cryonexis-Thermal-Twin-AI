"""Single well-mixed room. SI units unless stated otherwise."""

import json
import math
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data"
HOMES, ITEMS = [
    json.loads((DATA / f"{k}.json").read_text())
    for k in ("households", "interventions")
]
CITIES = {
    "Delhi": (28.61, 77.21),
    "Jaipur": (26.91, 75.79),
    "Shimla": (31.10, 77.17),
    "Lucknow": (26.85, 80.95),
    "Pune": (18.52, 73.86),
    "Srinagar": (34.08, 74.80),
}
WALL = {"Brick": 2.1, "Stone": 2.6, "Block": 1.6}
ROOF = {"Concrete": 3.2, "Sheet metal": 5.6}
GLASS = {"Single": 5.7, "Double": 2.8}
INS = {"None": 1, "Partial": 0.7, "Full": 0.4}
ACH = {"Low": 0.6, "Medium": 1.2, "High": 2.4}
OPTIONS = dict(
    city=CITIES,
    wall=WALL,
    roof=ROOF,
    glazing=GLASS,
    door=["Loose", "Fitted"],
    insulation=INS,
    draft=ACH,
)
LIMITS = dict(
    length=(2.0, 12.0),
    width=(2.0, 12.0),
    height=(2.0, 5.0),
    window=(0.0, 30.0),
    initial=(-10.0, 45.0),
    people=(0, 20),
    budget=(0, 100000),
    reference=(10.0, 25.0),
)


def validate(h, outdoor):
    if type(h) != dict or set(h) != set(OPTIONS) | set(LIMITS):
        raise ValueError("Check household fields.")
    for name, choices in OPTIONS.items():
        if type(h[name]) != str or h[name] not in choices:
            raise ValueError(f"Invalid {name}.")
    for name, (lo, hi) in LIMITS.items():
        v = h[name]
        if (
            type(v) not in (int, float)
            or (type(lo) is int and type(v) != int)
            or not lo <= v <= hi
        ):
            raise ValueError(f"Invalid {name}.")
    if h["window"] > 0.8 * 2 * (h["length"] + h["width"]) * h["height"]:
        raise ValueError("Window area cannot exceed 80% of gross wall area.")
    if (
        type(outdoor) != list
        or len(outdoor) != 12
        or any(type(t) not in (int, float) or not -60 <= t <= 60 for t in outdoor)
    ):
        raise ValueError("Expected twelve hourly temperatures.")


def simulate(h, outdoor, ids=(), scale=1.0):
    floor = h["length"] * h["width"]
    volume = floor * h["height"]
    opaque = 2 * (h["length"] + h["width"]) * h["height"] - h["window"]
    insulation = INS[h["insulation"]]
    losses = {
        "Walls": opaque * WALL[h["wall"]] * insulation,
        "Roof": floor * ROOF[h["roof"]] * insulation,
        "Windows": h["window"] * GLASS[h["glazing"]],
        "Air": 1200
        * volume
        * (ACH[h["draft"]] + (0.5 if h["door"] == "Loose" else 0))
        / 3600,
    }
    for i in ids:
        item = ITEMS[i]
        losses[item["target"]] *= item["factor"]
    losses["Air"] = max(losses["Air"], 1200 * volume * 0.5 / 3600)
    conductance = sum(losses.values()) * scale
    capacity = 1200 * volume + 120000 * floor
    decay = math.exp(-3600 * conductance / capacity)
    temps = [float(h["initial"])]
    for t in outdoor:
        equilibrium = t + h["people"] * 65 / conductance
        temps.append(equilibrium + (temps[-1] - equilibrium) * decay)

    def integral(values):
        return sum(values) - (values[0] + values[-1]) / 2

    return dict(
        temps=temps,
        minimum=min(temps),
        average=integral(temps) / 12,
        cdh=integral([max(0, h["reference"] - t) for t in temps]),
        losses={k: v * scale for k, v in losses.items()},
        capacity=capacity,
        ids=list(ids),
        cost=sum(ITEMS[i]["cost"] for i in ids),
    )
