import csv
from datetime import datetime

import pandas as pd

from .model import ITEMS
from .weather import IST

NOTICE = (
    "Experimental decision support only. The reference is analytical, not a medical safety limit. "
    "Seek professional building assessments and local emergency advice as needed. Keep essential ventilation, "
    "exits and combustion air clear. Never cover heat sources or attempt hazardous electrical work."
)
ASSUMPTIONS = (
    "One room, four exposed walls, roof, no ground or solar exchange. Constant hourly outdoor forcing. "
    "65 W/person, 1200 J/m³K air plus 120 kJ/m²K effective mass. Illustrative costs and coefficients. "
    "Sensitivity scales all heat losses together by ±20% with the chosen package fixed."
)


def names(ids):
    return " + ".join(ITEMS[i]["name"] for i in ids) or "No intervention"


def report(h, w, result, mode):
    base, best = result["base"], result["best"]
    rows = [
        ("Generated IST", datetime.now(IST).isoformat(timespec="seconds")),
        ("Run", mode),
        ("Weather", w["source"]),
        *h.items(),
        ("Plan", names(best["ids"])),
        ("Spend INR", best["cost"]),
        ("Unused INR", h["budget"] - best["cost"]),
        ("Assumptions", ASSUMPTIONS),
        ("Limitations", NOTICE),
    ]
    rows.extend(("Installation", ITEMS[i]["note"]) for i in best["ids"])
    for label, r in [("Baseline", base), ("Plan", best)]:
        rows.extend(
            (f"{label} {key}", round(r[key], 4))
            for key in ["minimum", "average", "cdh", "capacity"]
        )
        rows.extend(
            (f"{label} {key} W/K", round(v, 3)) for key, v in r["losses"].items()
        )
    rows.extend(
        (f"Loss ×{s} CDH before / after", f"{b:.3f} / {a:.3f}")
        for s, b, a in result["sensitivity"]
    )
    rows.extend(
        (t, f"{o} / {b:.3f} / {a:.3f}")
        for t, o, b, a in zip(
            w["times"], w["outdoor"] + ["end"], base["temps"], best["temps"]
        )
    )
    table = pd.DataFrame(
        rows,
        columns=[
            "Room · m, m², °C, INR, J/K, °C·h",
            "Value · hourly IST outdoor / baseline / plan (°C)",
        ],
    )
    html = """<!doctype html><meta charset="utf-8"><title>Cryonexis assessment</title>
    <style>body{font:16px system-ui;max-width:900px;margin:40px auto;color:#153148}
    table{border-collapse:collapse}td,th{padding:8px;text-align:left;border-bottom:1px solid #bcc}
    tr:nth-child(even){background:#eff8fa}</style><h1>Cryonexis · Household assessment</h1>"""
    return table.to_csv(index=False, quoting=csv.QUOTE_ALL).encode(
        "utf-8-sig"
    ), html + table.to_html(index=False, border=0)
