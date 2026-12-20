import os
from pathlib import Path
from core.insights import frontier, percent
from core.visuals import scene, impact, strategies, basket
from datetime import datetime

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from core.model import (
    ACH,
    GLASS,
    HOMES,
    INS,
    ITEMS,
    LIMITS,
    OPTIONS,
    ROOF,
    WALL,
    validate,
)
from core.optimizer import allocate, solve
from core.report import ASSUMPTIONS, NOTICE, names, report
from core.weather import DEMO, IST, forecast

# Only a private operator can opt in at process startup. No browser input
# (including query parameters and session state) selects this capability.
PRIVATE_AWS = os.environ.get("CRYONEXIS_PRIVATE_AWS") == "1"
if PRIVATE_AWS:
    from core.cloud import invoke, order_facts

st.set_page_config(
    page_title="Cryonexis · Thermal Twin AI", page_icon="static/mark.svg", layout="wide"
)
st.html(Path("assets/ui.css").read_text(encoding="utf8"))
pages = [
    "Overview",
    "Household Assessment",
    "Thermal Digital Twin",
    "Intervention Optimizer",
    "Community Impact",
    "AWS Integration",
    "Reports",
    "About and Methodology",
]
icons = [
    "space_dashboard",
    "home",
    "thermostat",
    "tune",
    "groups",
    "cloud",
    "description",
    "info",
]
s = st.session_state
s.setdefault("page", 0)
s.setdefault("home", HOMES[0].copy())
s.setdefault("live", False)
s.setdefault("cloud", False)
if not PRIVATE_AWS:
    s.cloud = False
    for key in ("test_ok", "remote", "remote_key", "verified"):
        s.pop(key, None)
s.setdefault("profile", "Demo · Delhi")
s.setdefault("revision", 0)


def go_to(i):
    if i == 1:
        for key in ("proposal", "proposed_live", "step"):
            s.pop(key, None)
        s.revision += 1
    s.page = i


def load(i=0):
    s.home = HOMES[i].copy()
    s.profile = "Demo · " + s.home["city"]
    s.live = s.cloud = False
    for key in ("selected_hour", "night_hour", "layer_name", "layer", "ref"):
        s.pop(key, None)
    s.revision += 1
    s.pop("cap", None)
    s.page = 0


@st.cache_data(ttl=1800, show_spinner="Preparing hourly weather…")
def weather(city, live, slot):
    return forecast(city, live)


def budget_change():
    s.home = {**s.home, "budget": s.cap}


def set_budget(amount):
    s.cap = amount
    budget_change()


def budget():
    s.setdefault("cap", h["budget"])
    st.slider(
        "Intervention budget · INR",
        0,
        max(10000, ((h["budget"] + 9999) // 10000) * 10000),
        key="cap",
        label_visibility="collapsed",
        format="₹%d",
        on_change=budget_change,
    )


def metrics(*pairs):
    with st.container(key=f"numbers{len(pairs)}"):
        for c, (title, value) in zip(st.columns(len(pairs)), pairs):
            c.metric(title, value)


def trajectory(hour=None):
    fig = go.Figure()
    for label, temps, c in [
        ("Outdoor", out + [out[-1]], "#899da9"),
        ("Baseline", base["temps"], "#2087c2"),
        ("Optimized", best["temps"], "#e9651b"),
    ]:
        fig.add_scatter(
            x=w["times"],
            y=temps,
            name=label,
            mode="lines" if label == "Outdoor" else "lines+markers",
            line=dict(
                color=c,
                width=2.6,
                dash="dot" if label == "Outdoor" else "solid",
                shape="hv" if label == "Outdoor" else "linear",
            ),
            fill="tozeroy" if label == "Outdoor" and min(out) >= 0 else None,
            fillcolor="rgba(117,171,201,.07)",
            marker=dict(size=5, color=c),
            hovertemplate=label + "  %{y:.2f} °C<extra></extra>",
        )
    fig.add_hline(
        y=h["reference"],
        line_dash="dash",
        line_color="#a9b9c1",
        annotation_text=f"{h['reference']:g}° reference",
        annotation_position="bottom right",
    )
    if hour is not None:
        fig.add_vline(x=w["times"][hour], line_width=1.4, line_color="#457490")
    fig.update_layout(
        hovermode="x unified",
        xaxis=dict(
            tickformat="%H:%M", hoverformat="%H:%M IST", nticks=7, showgrid=False
        ),
        yaxis=dict(ticksuffix="°", title="°C"),
    )
    show_chart(fig, 270)


def plan():
    st.html('<div class="kicker">RECOMMENDED PLAN</div>')
    st.html(f'<div class="warm">{names(best["ids"])}</div>')
    st.write(f"₹{cost:,} proposed · ₹{h['budget'] - cost:,} left")
    st.write(
        f"**{gain:.2f} °C·h** less cold exposure · minimum changes by **{delta:+.2f} °C**"
    )
    for i in best["ids"]:
        st.caption(ITEMS[i]["note"])
    if not cost:
        st.caption("No affordable package improves this analytical score.")


def thermal():
    """The slider uses the same 13 indoor states as the chart."""
    left, right = st.columns([1, 1.18], vertical_alignment="center")
    left.html('<div class="herohead">Thermal twin</div>')
    s.setdefault("layer", s.get("layer_name", "Optimized"))
    s.setdefault("night_hour", s.get("selected_hour", 0))
    scenario = right.segmented_control(
        "Thermal layer",
        ["Baseline", "Optimized"],
        key="layer",
        required=True,
        label_visibility="collapsed",
        width="stretch",
    )
    s.layer_name = scenario
    active = base if scenario == "Baseline" else best
    art = st.empty()
    readout = st.empty()
    index = st.select_slider(
        "Hour · IST",
        options=list(range(13)),
        format_func=lambda i: w["times"][i][-5:],
        key="night_hour",
        label_visibility="collapsed",
    )
    s.selected_hour = index
    st.html(
        '<div class="axis">'
        + "".join(f"<span>{w['times'][n][-5:]}</span>" for n in range(0, 13, 3))
        + "</div>"
    )
    art.html(scene(active, (base, best), out, index))
    readout.html(f"""<div class="pair"><b>{w["times"][index][-5:]} IST</b><span>Baseline <strong style="color:#146693">{base["temps"][index]:.2f}°</strong></span>
    <span>Optimized <strong>{best["temps"][index]:.2f}°</strong></span></div>""")
    return index


def spending_plan():
    st.html(
        f'<div class="flex"><div class="kicker">Budget limit</div><div class="budget-number">₹{h["budget"]:,}</div></div>'
    )
    budget()
    st.html(
        f'<div class="flex"><div class="herohead">Recommended plan</div><span class="kicker">{len(res["alternatives"])} evaluated</span></div>'
        + basket(best, h["budget"])
    )
    st.html(impact(base, best))
    st.button(
        "Compare strategies",
        type="primary",
        on_click=go_to,
        args=(3,),
        width="stretch",
        icon=":material/arrow_forward:",
    )


def split_twin(detail=False):
    a, b = st.columns([1.92, 1], gap="large")
    # Render the budget before the timeline to keep its widget identity stable.
    with b, st.container(key="workbench"):
        if detail:
            st.subheader(
                "Heat loss by component",
                help="Conductance is heat flow per degree of indoor–outdoor temperature difference.",
            )
            conductance()
            st.html(f'<div class="flex"><b>Limit</b><b>₹{h["budget"]:,}</b></div>')
            budget()
            st.button(
                "Adjust budget",
                on_click=go_to,
                args=(3,),
                width="stretch",
                type="primary",
            )
        else:
            spending_plan()
    with a, st.container(key="canvas"):
        hour = thermal()
    return hour


def show_chart(fig, height=280):
    fig.update_layout(
        height=height,
        margin=dict(l=4, r=12, t=25, b=8),
        template="plotly_white",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="DM, Segoe UI, sans-serif", color="#435c69", size=12),
        legend=dict(orientation="h", y=1.035, yanchor="bottom", x=0, font_size=11),
        hoverlabel=dict(
            bgcolor="#142934",
            font_color="white",
            bordercolor="#142934",
            font_family="DM, sans-serif",
        ),
        transition_duration=240,
    )
    fig.update_xaxes(gridcolor="#e6edf0", zeroline=False, automargin=True)
    fig.update_yaxes(gridcolor="#e6edf0", zeroline=False, automargin=True)
    st.plotly_chart(
        fig, theme=None, config={"displayModeBar": False, "scrollZoom": False}
    )


def conductance():
    fig = go.Figure()
    for r, label, c in [(base, "Baseline", "#3897cd"), (best, "Optimized", "#ef772f")]:
        fig.add_bar(
            x=list(r["losses"].values()),
            y=["Walls", "Roof", "Windows", "Air"],
            orientation="h",
            name=label,
            marker_color=c,
            hovertemplate="%{y} · %{x:.2f} W/K<extra>%{fullData.name}</extra>",
        )
    fig.update_layout(
        bargap=0.34, bargroupgap=0.1, xaxis_title="Conductance (W/K)", barcornerradius=4
    )
    show_chart(fig, 245)


def change_reference():
    s.home = {**s.home, "reference": s.ref}


def opportunity():
    rows, winners = frontier(h, out)
    x = [r["cost"] for r in winners]
    y = [base["cdh"] - r["cdh"] for r in winners]
    limit = max(rows[-1]["cost"], h["budget"], 1000)
    fig = go.Figure()
    fig.add_scatter(
        x=[r["cost"] for r in rows],
        y=[base["cdh"] - r["cdh"] for r in rows],
        mode="markers",
        marker=dict(color="#789cae", size=8),
        name="Packages",
        text=[names(r["ids"]) for r in rows],
        hovertemplate="%{text}<br>₹%{x:,} · %{y:.2f} °C·h avoided<extra></extra>",
    )
    fig.add_scatter(
        x=x + [limit],
        y=y + [y[-1]],
        mode="lines",
        line=dict(shape="hv", color="#1784b8", width=2),
        name="Best by budget",
        hovertemplate="₹%{x:,} cap · %{y:.2f} °C·h<extra></extra>",
    )
    fig.add_vline(x=h["budget"], line_dash="dot", line_color="#e75f16")
    fig.add_scatter(
        x=[cost],
        y=[gain],
        mode="markers",
        name="Selected",
        marker=dict(size=13, color="#e75f16", symbol="diamond"),
        hovertemplate="₹%{x:,} spent · %{y:.2f} °C·h<extra></extra>",
    )
    fig.update_layout(xaxis_title="Budget or spend (₹)", yaxis_title="Avoided °C·h")
    show_chart(fig, 315)
    st.caption(
        f"{len(res['alternatives'])} feasible at this limit · {len(rows)} across all costs. Dotted line marks the budget."
    )
    return next((r for r in winners if r["cost"] > h["budget"]), None)


h = s.home
now = datetime.now(IST)
w = weather(h["city"], s.live, (now.date(), now.hour >= 18))
out = w["outdoor"]
run_key = (tuple(h.items()), tuple(out))
if PRIVATE_AWS and s.cloud and s.get("remote_key") != run_key:
    try:
        with st.spinner("Verifying Lambda output…"):
            s.remote = invoke(h, out)
        s.remote_key = run_key
        s.verified = now.strftime("%d %b %Y · %H:%M IST")
    except Exception:
        s.cloud = False
        s.test_ok = False
        st.warning(
            "Lambda unavailable. Running locally. Check AWS login, function and region."
        )
mode = "AWS Lambda" if s.cloud else "Local Python"
res = s.remote if s.cloud else solve(h, out)
base, best = res["base"], res["best"]
cost = best["cost"]
gain = base["cdh"] - best["cdh"]
delta = best["minimum"] - base["minimum"]
with st.sidebar:
    st.html(
        '<div class="brand"><img src="/app/static/mark.svg" alt=""><div>Cryonexis<small>Thermal Twin AI</small></div></div>'
    )
    for i, (label, icon) in enumerate(zip(pages, icons)):
        if i in (0, 5):
            st.html(
                '<div class="kicker">'
                + ("Workspace" if i == 0 else "Resources")
                + "</div>"
            )
        st.button(
            label,
            icon=f":material/{icon}:",
            width="stretch",
            type="primary" if i == s.page else "secondary",
            on_click=go_to,
            args=(i,),
        )
    st.divider()
    st.html(
        f"""<div class="homeinfo"><b>{s.profile}</b>{h["length"]:g} × {h["width"]:g} m · {h["people"]} occupants<br>{h["wall"]} · {h["roof"]} roof</div>"""
    )
    st.button(
        "Start Assessment",
        on_click=go_to,
        args=(1,),
        icon=":material/add_home:",
        width="stretch",
    )
    st.button(
        "Load Demo Scenario",
        on_click=load,
        icon=":material/restart_alt:",
        width="stretch",
    )

day = datetime.fromisoformat(w["times"][0]).strftime("%d %b %Y")
heading = [
    "Overnight outlook",
    "Household assessment",
    "Thermal digital twin",
    "Intervention optimizer",
    "Community impact",
    "AWS integration",
    "Assessment report",
    "About the model",
][s.page]
context = (
    "Three synthetic homes · Shared winter night"
    if s.page == 4
    else f"{h['city']}　/　{day}　/　18:00 – 06:00 IST"
)
weather_label = (
    "Simulated · shared night"
    if s.page == 4
    else ("Live · Open-Meteo" if w["source"].startswith("Open") else w["source"])
)
compute = "Local allocation" if s.page == 4 else mode
status = (
    "Lambda verified"
    if s.get("test_ok")
    else "Lambda check failed"
    if s.get("test_ok") is False
    else ""
)
st.html(f"""<div class="headline"><div><div role="heading" aria-level="1" class="page-name">{heading}</div>
<div class="subtitle">{context}</div></div><div class="context">
<span><i class="dot {"demo" if "Simulated" in weather_label else "online"}"></i>{weather_label}</span>
<span><i class="dot {"online" if compute == "AWS Lambda" else ""}"></i>{compute}</span>
{f"<span>{status}</span>" if status and s.page != 4 else ""}</div></div>""")
if "unavailable" in w["source"] and s.page != 4:
    st.warning("Forecast unavailable. Using simulated winter data.")
if s.page == 0:
    hour = split_twin()
    st.divider()
    left, right = st.columns([1.92, 1], gap="large")
    with left:
        st.subheader(
            "Overnight temperatures",
            help="The dotted reference is a comparison benchmark. Move Hour on the house to inspect a temperature.",
        )
        trajectory(hour)
    with right:
        st.html(strategies(res))
    if s.live and w["humidity"] is not None:
        st.caption(
            f"18:00 humidity {w['humidity']}% · wind {w['wind'] if w['wind'] is not None else '—'} km/h"
        )
    reductions = [b - a for _, b, a in res["sensitivity"]]
    st.caption(
        f"Outdoor low {min(out):.1f} °C · With ±20% heat loss, the plan avoids {min(reductions):.2f}–{max(reductions):.2f} °C·h. Schematic colors show modeled heat flow."
    )
elif s.page == 1:
    st.html('<div class="kicker">Load a sample home</div>')
    with st.container(key="presets"):
        for i, c in enumerate(st.columns(3)):
            item = HOMES[i]
            c.button(
                item["city"] + " · " + item["wall"],
                on_click=load,
                args=(i,),
                width="stretch",
                icon=":material/cottage:",
            )
    draft = s.get("proposal", h)
    step = s.get("step", 0)
    stage_names = ["01  Room", "02  Fabric", "03  Night"]
    labels = dict(
        length="Length (m)",
        width="Width (m)",
        height="Height (m)",
        window="Window area (m²)",
        initial="Initial indoor (°C)",
        people="Occupants",
        budget="Budget (₹)",
        reference="Reference (°C)",
    )
    hints = {
        "draft": "Air changes per hour. Low 0.6, medium 1.2, high 2.4.",
        "glazing": "The window construction affects conductive loss.",
        "insulation": "Adjusts heat transfer through walls and roof.",
        "reference": "Analytical comparison benchmark only.",
        "initial": "Indoor temperature at 18:00 IST.",
    }
    sections = [
        (
            "Set up the room",
            "Use interior dimensions for a single occupied room.",
            [("city", "people", "budget"), ("length", "width", "height")],
        ),
        (
            "Describe the envelope",
            "Include glazing area across all four walls. Use zero if the room has no windows.",
            [("wall", "roof", "insulation"), ("window", "glazing", "door")],
        ),
        (
            "Define the night",
            "Set the starting temperature and the reference used for degree-hours.",
            [("draft", "initial", "reference")],
        ),
    ]
    new = {}
    with st.form(f"assessment{s.revision}", enter_to_submit=False):
        advance = None
        with st.container(key="steps"):
            for n, c in enumerate(st.columns(3)):
                if c.form_submit_button(
                    stage_names[n],
                    type="primary" if n == step else "secondary",
                    disabled=n == step,
                    width="stretch",
                ):
                    advance = n
        for i, (title, hint, groups) in enumerate(sections):
            with st.container(key=f"stage{i}" if i == step else f"inactiveStep{i}"):
                st.subheader(title)
                st.caption(hint)
                for group in groups:
                    for col, k in zip(st.columns(3), group):
                        if k in OPTIONS:
                            opts = list(OPTIONS[k])
                            new[k] = col.selectbox(
                                k.title(),
                                opts,
                                index=opts.index(draft[k]),
                                help=hints.get(k),
                            )
                        else:
                            lo, hi = LIMITS[k]
                            new[k] = col.number_input(
                                labels[k],
                                lo,
                                hi,
                                type(lo)(draft[k]),
                                step=1 if type(lo) == int else 0.1,
                                help=hints.get(k),
                            )
                if i < 2:
                    if st.form_submit_button(
                        ["Next · Building fabric", "Next · Night settings"][i],
                        type="primary",
                        icon=":material/arrow_forward:",
                    ):
                        advance = i + 1
                else:
                    live = st.checkbox(
                        "Use Open-Meteo for the next overnight forecast",
                        value=s.get("proposed_live", s.live),
                    )
                    run = st.form_submit_button(
                        "Run assessment", type="primary", icon=":material/play_arrow:"
                    )
    if advance is not None:
        s.step, s.proposal, s.proposed_live = advance, new, live
        s.revision += 1
        st.rerun()
    if run:
        try:
            validate(new, DEMO)
        except ValueError as exc:
            st.error(f"{exc} Review Room and Fabric before running again.")
        else:
            s.home, s.live, s.profile = new, live, "Custom · " + new["city"]
            s.pop("cap", None)
            s.revision += 1
            s.page = 2
            st.rerun()
    st.caption(
        "Use the numbered steps to revisit a step. Changes apply when you run the assessment."
    )
elif s.page == 2:
    hour = split_twin(True)
    st.caption(
        "Positive watts leave the room. Colors represent modeled heat flow, not sensor readings. The final hour holds the last outdoor value."
    )
    left, right = st.columns([1.92, 1], gap="large")
    with left:
        st.subheader("Overnight temperatures")
        trajectory(hour)
    with right:
        st.html(strategies(res))
    st.subheader("Sensitivity to heat loss")
    st.table(
        pd.DataFrame(
            res["sensitivity"],
            columns=["Loss multiplier", "Baseline °C·h", "Plan °C·h"],
        )
        .set_index("Loss multiplier")
        .round(2)
    )
    st.caption(ASSUMPTIONS)

elif s.page == 3:
    control, ref = st.columns([3, 1], vertical_alignment="center")
    with control:
        st.html(
            f'<div class="flex"><span class="kicker">Spending limit</span><b>₹{h["budget"]:,}</b></div>'
        )
        budget()
    with ref:
        s.setdefault("ref", float(h["reference"]))
        st.number_input(
            "Reference (°C)",
            10.0,
            25.0,
            step=0.5,
            key="ref",
            on_change=change_reference,
            help="Analytical benchmark for accumulating degree-hours. No medical interpretation.",
        )
    with st.container(key="quickBudget"):
        for column, amount in zip(st.columns(4), (0, 1500, 4200, 8000)):
            column.button(
                f"₹{amount:,}",
                on_click=set_budget,
                args=(amount,),
                width="stretch",
                type="primary" if amount == h["budget"] else "secondary",
            )
    metrics(
        ("Plan cost", f"₹{cost:,}"),
        ("Minimum", f"{best['minimum']:.2f} °C"),
        ("Cold avoided", f"{gain:.2f} °C·h"),
        ("°C·h per ₹", f"{gain / cost:.5f}" if cost else "—"),
    )
    a, b = st.columns([1.65, 1], gap="large")
    with a, st.container(key="panelopportunity"):
        st.subheader(
            "Cost and thermal benefit",
            help="Each step marks the cheapest budget that unlocks a better outcome.",
        )
        upgrade = opportunity()
    with b, st.container(key="panelrecommend"):
        st.html('<div class="kicker">Optimal package</div>' + basket(best, h["budget"]))
        if upgrade:
            st.markdown(f"**Next improvement**　+₹{upgrade['cost'] - h['budget']:,}")
            st.caption(
                f"At ₹{upgrade['cost']:,}, the best combination avoids another {best['cdh'] - upgrade['cdh']:.2f} °C·h."
            )
            st.button(
                f"Preview ₹{upgrade['cost']:,} budget",
                on_click=set_budget,
                args=(upgrade["cost"],),
                width="stretch",
                icon=":material/trending_up:",
            )
        else:
            st.caption(
                "Increasing this budget brings no further reduction with the current catalog."
            )
        if best["ids"]:
            with st.expander("Installation notes"):
                for i in best["ids"]:
                    st.caption(ITEMS[i]["note"])
    worst = max(base["losses"], key=base["losses"].get)
    lower = h["budget"] // 2
    other = solve(dict(h, budget=lower), out)["best"]
    facts = [
        f"{worst} accounts for {base['losses'][worst] / sum(base['losses'].values()):.0%} of baseline heat loss per degree.",
        f"Of {len(res['alternatives'])} feasible packages, the chosen plan minimizes cold degree-hours, saving {res['greedy']['cdh'] - best['cdh']:.2f} °C·h versus cheapest first. Lower cost breaks ties.",
        f"At ₹{lower:,}, the model selects {names(other['ids'])} with {other['cdh']:.2f} °C·h.",
        f"Each degree below {h['reference']:g} °C for one hour adds one degree-hour. This benchmark is for comparison only.",
    ]
    source = "Local explanation engine"
    if PRIVATE_AWS and os.getenv("CRYONEXIS_BEDROCK_MODEL") and st.button(
        "Prioritize facts with Bedrock · may incur charges"
    ):
        try:
            facts = order_facts(facts)
            source = "Local facts prioritized by Amazon Bedrock"
        except Exception:
            st.warning("Bedrock unavailable or invalid response. Using local order.")
    a, b = st.columns([1.65, 1], gap="large")
    with a:
        st.subheader("Overnight temperatures")
        trajectory()
    with b:
        st.html(strategies(res))
    with st.expander("Why this package?"):
        st.caption(source)
        for fact in facts:
            st.write("• " + fact)
    with st.expander("All feasible packages"):
        st.dataframe(
            pd.DataFrame(
                [
                    dict(Package=names(ids), INR=c, CDH=v)
                    for ids, c, v in res["alternatives"]
                ]
            ).sort_values("CDH"),
            hide_index=True,
        )
    with st.expander("Illustrative product assumptions"):
        st.write(
            "Film and window seals compete for frame space in this catalog. Air reductions compound with a model floor of 0.5 air changes per hour."
        )
        for item in ITEMS:
            st.markdown(
                f"**{item['name']} · ₹{item['cost']}**  —  {item['condition']} · {item['target']} × {item['factor']}"
            )
            st.caption(item["note"])
elif s.page == 4:
    pool = st.slider("Shared funding · INR", 0, 30000, 6000, 50)
    spent, total, rows = allocate(HOMES, DEMO, pool)
    metrics(
        ("Funded / evaluated", f"{sum(r['cost'] > 0 for r, _ in rows)} / {len(rows)}"),
        ("Allocated", f"₹{spent:,}"),
        ("Utilization", f"{spent / pool:.1%}" if pool else "—"),
        ("Avoided °C·h", f"{total:.2f}"),
    )
    table = pd.DataFrame(
        [
            {
                "Home": f"H{i + 1:02} · {HOMES[i]['wall']}",
                "Package": names(r["ids"]),
                "INR": r["cost"],
                "Avoided °C·h": round(g, 2),
            }
            for i, (r, g) in enumerate(rows)
        ]
    ).set_index("Home")
    after = sum(r["cdh"] for r, _ in rows)
    before = after + total
    a, b = st.columns([1, 1.4])
    with a, st.container(key="panelpool"):
        st.subheader("Shared fund")
        st.progress(
            spent / pool if pool else 0.0,
            text=f"₹{spent:,} allocated · ₹{pool - spent:,} remaining",
        )
        st.subheader("Aggregate cold exposure")
        st.html(f'<div class="warm">{before:.2f} → {after:.2f} °C·h</div>')
        st.caption(f"{percent(before, after):.1f}% reduction across {len(rows)} homes")
    with b, st.container(key="panelhomes"):
        st.subheader("Exposure by household · °C·h")
        allocation = go.Figure()
        for label, column, ink in [
            ("Baseline", [r["cdh"] + g for r, g in rows], "#499bcd"),
            ("Allocated", [r["cdh"] for r, _ in rows], "#ee7939"),
        ]:
            allocation.add_bar(
                y=table.index,
                x=column,
                orientation="h",
                name=label,
                marker_color=ink,
                hovertemplate="%{y} · %{x:.2f} °C·h<extra>" + label + "</extra>",
            )
        allocation.update_layout(barcornerradius=5, bargroupgap=0.1, bargap=0.32)
        show_chart(allocation, 235)
    st.dataframe(
        table,
        width="stretch",
        column_config={
            "Avoided °C·h": st.column_config.ProgressColumn(
                "Avoided °C·h",
                min_value=0,
                max_value=max(1, table["Avoided °C·h"].max()),
                format="%.2f",
            )
        },
    )
    st.caption(
        "A multiple-choice knapsack allocates one package per home from the shared fund. Equal improvements favor lower cost."
    )
    st.caption(
        "This can exclude expensive homes. It gives no priority for household size, vulnerability or geography. Review allocation with community representatives before use."
    )
elif s.page == 5 and not PRIVATE_AWS:
    st.subheader("Private Lambda integration")
    st.write(
        "This demo runs the thermal model and optimizer in Python on the Streamlit server. "
        "AWS requests are disabled for visitors."
    )
    st.html("""<div class="route"><section><span>01 · INPUT</span><strong>Room + forecast</strong></section><i>→</i>
      <section><span>02 · LOCAL PYTHON</span><strong>Simulation & search</strong></section><i>→</i>
      <section><span>03 · OUTPUT</span><strong>Plan + report</strong></section></div>""")
    st.subheader("Archived verification · 19 December 2026")
    st.caption(
        "Before the redesign, a signed Lambda invocation in Mumbai matched the local result. "
        "The image below shows that earlier test, not the current session."
    )
    st.image("assets/aws-verified.png", width="stretch")
elif s.page == 5:
    metrics(
        ("Execution", mode),
        ("Region", "ap-south-1"),
        (
            "Verification",
            "Matched"
            if s.get("test_ok")
            else "Not checked"
            if "test_ok" not in s
            else "Failed",
        ),
    )
    st.html("""<div class="route"><section><span>01 · INPUT</span><strong>Room + forecast</strong></section><i>→</i>
      <section><span>02 · BOTO3</span><strong>Signed request</strong></section><i>→</i>
      <section><span>03 · LAMBDA</span><strong>Simulation & search</strong></section><i>→</i>
      <section><span>04 · LOCAL</span><strong>Result check</strong></section></div>""")

    if s.get("remote"):
        rr = s.remote["best"]
        with st.container(key="panelresult"):
            st.html(
                f'<div class="kicker">Last verified response · {s.verified}</div><div class="warm">{names(rr["ids"])}</div>'
            )
            st.write(
                f"₹{rr['cost']:,} proposed · {rr['cdh']:.3f} °C·h · {rr['minimum']:.2f} °C minimum · {len(s.remote['alternatives'])} packages"
            )
            if s.remote_key != run_key:
                st.caption(
                    "This result belongs to earlier inputs. Test again to verify the current household."
                )
    else:
        st.write(
            "Test the private connection for this room to compare Lambda with the local solver."
        )
    st.caption(
        "Bedrock · "
        + (
            "model configured, access unverified"
            if os.getenv("CRYONEXIS_BEDROCK_MODEL")
            else "unconfigured · local explanations"
        )
    )
    st.caption(
        "Testing sends anonymous room inputs and twelve temperatures to Lambda. Each request may incur charges. Cloud mode repeats this when inputs change."
    )
    if st.button("Test AWS Connection", type="primary"):
        try:
            with st.spinner("Calling Lambda and comparing results…"):
                answer = invoke(h, out)
            s.remote, s.remote_key = answer, run_key
            s.verified = datetime.now(IST).strftime("%d %b %Y · %H:%M:%S IST")
            s.test_ok = True
        except Exception:
            s.test_ok = False
            s.cloud = False
        st.rerun()
    if s.get("test_ok") is False:
        st.error(
            "Verification failed. Check login, region, function name and InvokeFunction permission. Local mode active."
        )
    if s.get("test_ok"):
        if st.button(
            "Switch to local" if s.cloud else "Use Lambda for household changes"
        ):
            s.cloud = not s.cloud
            st.rerun()
elif s.page == 6:
    a, b = st.columns([1.65, 1], gap="large")
    with b:
        st.html(strategies(res))
    with a, st.container(key="panelreport"):
        st.html(
            f'<div class="kicker">Cryonexis　 /　 {day}</div><div class="page-name">{h["city"]} · {h["wall"]} home</div>'
        )
        st.write(
            f"{h['length']:g} × {h['width']:g} × {h['height']:g} m　·　{h['people']} occupants　·　{h['draft']} drafts"
        )
        st.divider()
        plan()
        st.caption(
            "Includes the room description, hourly timeline, uncertainty, assumptions and installation guidance."
        )
    csv, html = report(h, w, res, mode)
    c1, c2 = st.columns(2)
    c1.download_button(
        "Download CSV", csv, "cryonexis.csv", "text/csv", width="stretch"
    )
    c2.download_button(
        "Download HTML report", html, "cryonexis.html", "text/html", width="stretch"
    )
    st.caption("Open the HTML in a browser to print or save as PDF.")
else:
    st.write("Cryonexis · Piyush Bhor · Solo entry · AI for Social Good")
    metrics(
        ("Thermal capacity", f"{base['capacity'] / 1e6:.2f} MJ/K"),
        ("Baseline conductance", f"{sum(base['losses'].values()):.1f} W/K"),
        ("Internal gains", f"{65 * h['people']} W"),
    )
    left, right = st.columns(2)
    with left, st.container(key="panelbalance"):
        st.subheader("Single-zone energy balance")
        st.latex(r"C\,dT/dt = H(T_{out}-T)+65N")
        st.write(
            "C is effective thermal capacity. H combines material and air losses. N is occupancy. We solve each hourly interval analytically."
        )
        st.caption(ASSUMPTIONS)
    with right, st.container(key="panelobjective"):
        st.subheader("Budget objective")
        st.latex(r"\min_{S:\,\mathrm{cost}(S)\le B}\int (T_{ref}-T_S(t))_+\,dt")
        st.write(
            f"One hour at 1 °C below the {h['reference']:g} °C reference adds 1 °C·h. The model sums these deficits using the trapezoidal rule."
        )
        st.caption(
            "Every eligible package gets a fresh simulation. The lower cost wins a tie. Window seals and film compete for the same frame space."
        )
    with st.expander("Engineering assumptions and coefficients"):
        for label, group in [
            ("Wall U · W/m²K", WALL),
            ("Roof U · W/m²K", ROOF),
            ("Glazing U · W/m²K", GLASS),
            ("Insulation multiplier", INS),
            ("Air changes per hour", ACH),
        ]:
            st.write(
                f"**{label}**  ·  " + "  /  ".join(f"{k} {v}" for k, v in group.items())
            )
        st.caption("Loose doors add 0.5 air changes per hour.")
    st.write(
        "All model values and product prices are illustrative. Humidity and wind are contextual only. No sensor calibration or field validation."
    )
    st.markdown(
        "Forecasts by [Open-Meteo](https://open-meteo.com/) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Demo data are synthetic."
    )
st.divider()
st.caption(NOTICE)
if s.live:
    st.markdown(
        "[Weather data by Open-Meteo](https://open-meteo.com/) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)"
    )
