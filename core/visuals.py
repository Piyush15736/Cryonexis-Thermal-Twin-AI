"""Present calculated model data without changing the solver."""

from base64 import b64encode
from .insights import snapshot, percent
from .report import names
from .model import ITEMS


def color(value):
    stops = ((38, 144, 216), (73, 184, 236), (255, 147, 55), (244, 88, 27))
    x = min(max(value, 0), 1) * 3
    i = min(int(x), 2)
    return "#" + "".join(
        f"{round(a + (b - a) * (x - i)):02x}" for a, b in zip(stops[i], stops[i + 1])
    )


def thermal_svg(result, scenarios, outdoor, index):
    """Transparent overlay aligned with the architecture in static/house.png."""
    _, _, flow = snapshot(result, outdoor, index)
    peak = max(
        1,
        *[
            abs(v)
            for r in scenarios
            for t in range(13)
            for v in snapshot(r, outdoor, t)[2].values()
        ],
    )
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 880 390" font-family="Segoe UI,Arial,sans-serif">',
        "<style>@media(prefers-reduced-motion:no-preference){.flow{stroke-dasharray:6 6;animation:drift 1.6s linear infinite}@keyframes drift{to{stroke-dashoffset:-24}}}</style>",
    ]
    # Coordinates are in the shared 880 × 390 drawing space.
    for key, title, x, y, tx, ty, vector in [
        ("Roof", "Roof", 14, 40, 343, 112, (8, -58)),
        ("Windows", "Windows", 14, 247, 314, 210, (-28, -33)),
        ("Air", "Infiltration", 720, 55, 640, 175, (48, -52)),
        ("Walls", "Walls", 720, 252, 700, 223, (40, -14)),
    ]:
        amount = flow[key]
        scale = abs(amount) / peak
        ink = color(scale)
        left = x < 100
        edge = x + 146 if left else x
        elbow = (edge + tx) / 2
        mid = y + 38
        parts.append(f"<g><title>{title} · {amount:.1f} W</title>")
        if abs(amount) > 0.01:
            dx, dy = vector
            length = 0.45 + 0.55 * scale
            dx, dy = dx * length, dy * length
            for j in (-1, 0, 1):
                a, b = tx + j * 13, ty + j * 5
                u, v = a + dx, b + dy
                if amount < 0:
                    a, b, u, v = u, v, a, b
                parts.append(
                    f'<path class="flow" d="M{a} {b} Q{(a + u) / 2 + 6} {(v + b) / 2} {u} {v}" fill="none" stroke="{ink}" stroke-opacity=".95" stroke-linecap="round" stroke-width="{2 + 3 * scale}"/>'
                )
            parts.append(
                f'<circle cx="{tx}" cy="{ty}" r="{12 + 24 * scale}" fill="{ink}" opacity=".23"/>'
            )
        parts.append(f"""<path d="M{edge} {mid} H{elbow} L{tx} {ty}" fill="none" stroke="white" stroke-width="3.5" opacity=".85"/>
        <path d="M{edge} {mid} H{elbow} L{tx} {ty}" fill="none" stroke="#48616e" stroke-width="1.45"/>
        <circle cx="{tx}" cy="{ty}" r="10" fill="{ink}" stroke="white" stroke-width="3"/>
        <rect x="{x}" y="{y}" width="146" height="75" rx="14" fill="white" opacity=".94"/>
        <circle cx="{x + 18}" cy="{y + 23}" r="5" fill="{ink}"/>
        <text x="{x + 31}" y="{y + 29}" fill="#3f5560" font-size="17" font-weight="500">{title}</text>
        <text x="{x + 14}" y="{y + 59}" fill="#132932" font-size="23" font-weight="650">{amount:.1f} W</text></g>""")
    return "".join(parts) + "</svg>"


def scene(result, scenarios, outdoor, index):
    svg = thermal_svg(result, scenarios, outdoor, index)
    _, ambient, flow = snapshot(result, outdoor, index)
    alt = ", ".join(f"{key} {v:.1f} watts" for key, v in flow.items())
    encoded = b64encode(svg.encode()).decode()
    compact = "".join(f"<span>{k} <b>{v:.1f} W</b></span>" for k, v in flow.items())
    return f"""<div class="stage"><img class="building" alt="Illustrative winter house cutaway" src="/app/static/house.png">
       <img class="overlay" alt="{alt}" src="data:image/svg+xml;base64,{encoded}"></div>
       <div class="compactFlows">{compact}</div><div class="scale"><span>Outside <b>{ambient:.1f} °C</b></span><span class="ramp">Low <i></i> High</span>
       <span>Net flow <b>{sum(flow.values()):+.0f} W</b></span></div>"""


def strategies(res):
    html = '<div class="ranking"><div class="kicker">Strategy comparison · °C·h</div>'
    for k, title in [
        ("base", "No intervention"),
        ("greedy", "Cheapest first"),
        ("best", "Optimized"),
    ]:
        r = res[k]
        fraction = r["cdh"] / max(
            0.001, max(res[j]["cdh"] for j in ["base", "best", "greedy"])
        )
        html += f"""<div class="rank {k}"><div class="flex"><b>{title}</b><strong>{r["cdh"]:.2f}</strong></div>
        <div class="track"><i style="width:{100 * fraction:.2f}%"></i></div>
        <small>₹{r["cost"]:,} · Low {r["minimum"]:.2f} °C · Mean {r["average"]:.2f} °C</small>
        <div class="rankplan">{names(r["ids"])}</div></div>"""
    return html + "</div>"


def basket(best, budget):
    rows = "".join(
        f'<div class="purchase"><span>{ITEMS[i]["name"]}</span><b>₹{ITEMS[i]["cost"]:,}</b></div>'
        for i in best["ids"]
    )
    return f"""<div class="basket">{rows or "No purchase improves this score within budget."}
    <div class="flex total"><b>₹{best["cost"]:,} total</b><span>₹{budget - best["cost"]:,} left</span></div></div>"""


def impact(base, best):
    gain = base["cdh"] - best["cdh"]
    pct = percent(base["cdh"], best["cdh"])
    text = f"{pct:.1f}% less exposure" if pct is not None else "No baseline deficit"
    return f"""<div class="impact"><div><span>Cold exposure avoided</span>
     <strong>{gain:.2f} <small>°C·h</small></strong></div><b>{text}</b></div>"""
