from .insights import snapshot, percent
from .report import names
from .model import ITEMS

CYAN = "#51dbf1"
GOLD = "#ffb661"


def color(value):
    stops = ((40, 131, 229), (45, 211, 227), (255, 192, 89), (255, 120, 54))
    x = min(max(value, 0), 1) * 3
    i = min(int(x), 2)
    return "#" + "".join(
        f"{round(a + (b - a) * (x - i)):02x}" for a, b in zip(stops[i], stops[i + 1])
    )


def thermal_svg(result, scenarios, outdoor, index):
    """Isometric cutaway. Color encodes magnitude on a common scale for both runs."""
    indoor, ambient, loss = snapshot(result, outdoor, index)
    peak = max(
        1,
        *[
            abs(v)
            for r in scenarios
            for t in range(13)
            for v in snapshot(r, outdoor, t)[2].values()
        ],
    )
    roof, wall, window, air = [
        color(abs(loss[k]) / peak) for k in ("Roof", "Walls", "Windows", "Air")
    ]
    labels = ""
    for key, x, y, tx, ty in [
        ("Roof", 12, 39, 258, 65),
        ("Walls", 12, 183, 204, 170),
        ("Air", 478, 50, 406, 108),
        ("Windows", 478, 189, 376, 164),
    ]:
        c = color(abs(loss[key]) / peak)
        start = x + 4 if x > 300 else x + 103
        labels += f"""<path d="M{start} {y + 12} H{(start + tx) / 2} L{tx} {ty}" stroke="{c}" fill="none" stroke-width="1.5"/>
        <circle cx="{tx}" cy="{ty}" r="4" fill="{c}" stroke="#e3faff"/>
        <text x="{x}" y="{y}" fill="#bcd2e7" font-size="14">{"Infiltration" if key == "Air" else key}</text>
        <text x="{x}" y="{y + 24}" font-size="20" font-weight="650" fill="{c}">{loss[key]:.1f} W</text>"""
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 274" font-family="Segoe UI, sans-serif">
    <defs>
    <pattern id="mesh" width="40" height="16" patternUnits="userSpaceOnUse"><path d="M0 0 40 16M0 16 40 0" fill="none" stroke="#62cef0" opacity=".18"/></pattern>
    <pattern id="tile" width="22" height="11" patternUnits="userSpaceOnUse" patternTransform="skewY(21)"><path d="M0 0H22V11" fill="none" stroke="#e0ffff" opacity=".36"/></pattern>
    <linearGradient id="slab" x2=".3" y2="1"><stop stop-color="{wall}"/><stop offset="1" stop-color="#102744"/></linearGradient>
    <linearGradient id="top" x2=".85" y2="1"><stop stop-color="#15314f"/><stop offset=".78" stop-color="{roof}"/></linearGradient>
    <radialGradient id="glow"><stop stop-color="{roof}" stop-opacity=".34"/><stop offset="1" stop-color="{roof}" stop-opacity="0"/></radialGradient>
    </defs>
    <ellipse cx="300" cy="131" rx="214" ry="132" fill="url(#glow)"/>
    <path d="M66 169 293 79 534 173 304 268Z" fill="url(#mesh)"/>
    <g stroke="#a8ebff" stroke-width="1.3" stroke-linejoin="round">
    <path d="M140 182 303 116 464 182 301 249Z" fill="#142f47"/>
    <path d="M140 182v7l161 67v-7zm161 67 163-67v7l-163 67z" fill="#10283f"/>
    <path d="M174 181V91l127 49v94Z" fill="url(#slab)"/>
    <path d="M301 234v-94l64-83 65 33v91Z" fill="#0c2036" stroke="{wall}" stroke-width="5"/>
    <path d="M308 221v-78l55-72 60 26v79Z" fill="url(#slab)" opacity=".65"/>
    <path d="M308 221v-61l25-9v39l90-34v20Z" fill="#193a5a"/>
    <path d="M308 221l25-31 90-34v20Z" fill="{wall}" opacity=".85"/>
    <path d="M160 94 232 12 369 63 297 148Z" fill="url(#top)"/>
    <path d="M160 94 232 12 369 63 297 148Z" fill="url(#tile)"/>
    <path d="M160 94v7l137 54v-7Z" fill="#102840"/>
    <path d="M297 148 369 63l72 26v8l-72-26-72 84Z" fill="{roof}"/>
    <path d="M337 133l67-26v44l-67 26Z" fill="{window}" stroke-width="3"/>
    <path d="M359 124v44m22-53v44m-44-4 67-26" stroke="#103453" stroke-width="3"/>
    <path d="M197 127l76 30v38l-76-30Z" fill="#0a182e" opacity=".9"/>
    <text transform="translate(205 155) skewY(21)" stroke="none" fill="#fff" font-size="17" font-weight="bold">{indoor:.1f}°C</text>
    <path d="M191 187l92 38m-92-42 92 38" stroke="{wall}"/>
    <g stroke="{air}" fill="none" stroke-linecap="round" stroke-width="3">
    <path d="M397 111q24-17 43-4t20-9m-60 23q20-15 36-7t20 3m-52 5q17-5 28 1"/>
    </g></g>{labels}
    <text x="12" y="259" fill="#90b1ca" font-size="14">Outside {ambient:.1f}°C</text>
    <text x="585" y="259" text-anchor="end" fill="#b8cfdf" font-size="14">Net {sum(loss.values()):+.0f} W</text>
    </svg>"""


def summary(base, best, out, sensitivity):
    def cell(k, v, unit, hint, c):
        return f'<div class="tile" style="--accent:{c}"><small>{k}</small><strong>{v}<i>{unit}</i></strong><span>{hint}</span></div>'

    gain = base["cdh"] - best["cdh"]
    pct = percent(base["cdh"], best["cdh"])
    values = [b - a for _, b, a in sensitivity]
    return (
        '<div class="tiles">'
        + "".join(
            [
                cell(
                    "Outdoor low",
                    f"{min(out):.1f}",
                    "°C",
                    "Overnight forcing",
                    "#99b6ed",
                ),
                cell(
                    "Indoor low",
                    f"{base['minimum']:.2f}",
                    "°C",
                    "Before intervention",
                    CYAN,
                ),
                cell(
                    "Optimized low",
                    f"{best['minimum']:.2f}",
                    "°C",
                    f"{best['minimum'] - base['minimum']:+.2f} °C at minimum",
                    GOLD,
                ),
                cell(
                    "Cold exposure avoided",
                    f"{gain:.2f}",
                    "°C·h",
                    f"{pct:.1f}% reduction"
                    if pct is not None
                    else "Zero baseline deficit",
                    "#62e4bf",
                ),
                cell(
                    "Sensitivity range",
                    f"{min(values):.1f}–{max(values):.1f}",
                    "°C·h",
                    "Avoided at ±20% loss",
                    "#b5acff",
                ),
            ]
        )
        + "</div>"
    )


def strategies(res):
    html = '<div class="strategies">'
    for k, title in [
        ("base", "Baseline"),
        ("greedy", "Cheapest first"),
        ("best", "Optimized"),
    ]:
        r = res[k]
        html += f"""<div class="strategy {k}"><small>{title} · ₹{r["cost"]:,}</small>
          <strong>{r["cdh"]:.2f} <i>°C·h</i></strong>
          <span>Low {r["minimum"]:.2f} °C · Mean {r["average"]:.2f} °C</span>
          <div>{names(r["ids"])}</div></div>"""
    return html + "</div>"


def basket(best, budget):
    rows = "".join(
        f'<div class="purchase"><span>{ITEMS[i]["name"]}</span><b>₹{ITEMS[i]["cost"]:,}</b></div>'
        for i in best["ids"]
    )
    return f"""<div class="basket">{rows or "No affordable improvement for this night."}
    <div class="purchase total"><b>₹{best["cost"]:,} proposed</b><span>₹{budget - best["cost"]:,} left</span></div></div>"""
