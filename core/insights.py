"""Derived dashboard views. Keep the thermal engine and scoring unchanged."""

from .optimizer import plans


def percent(before, after):
    return 100 * (before - after) / before if before else None


def snapshot(result, outdoor, index):
    if not 0 <= index <= len(outdoor):
        raise ValueError("Unknown hour")
    indoor = result["temps"][index]
    ambient = outdoor[min(index, len(outdoor) - 1)]
    return (
        indoor,
        ambient,
        {k: v * (indoor - ambient) for k, v in result["losses"].items()},
    )


def frontier(home, outdoor):
    """Enumerate cost points once and find every threshold at which the winner changes."""
    rows = sorted(
        plans(dict(home, budget=100000), outdoor), key=lambda r: (r["cost"], r["cdh"])
    )
    winners = []
    for row in rows:
        if not winners or row["cdh"] < winners[-1]["cdh"]:
            winners.append(row)
    return rows, winners
