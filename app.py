import os
from pathlib import Path
from core.insights import frontier, percent
from core.visuals import thermal_svg, summary, strategies, basket
from datetime import datetime

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from core.cloud import invoke, order_facts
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

st.set_page_config(
    page_title="Cryonexis · Thermal Twin AI", page_icon="assets/mark.svg", layout="wide"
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
s.setdefault("profile", "Demo · Delhi")
s.setdefault("revision", 0)


def go_to(i):
    s.page = i


def load(i=0):
    s.home = HOMES[i].copy()
    s.profile = "Demo · " + s.home["city"]
    s.live = s.cloud = False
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
        label_visibility="hidden",
        format="₹%d",
        on_change=budget_change,
    )


def metrics(*pairs):
    for c, (title, value) in zip(st.columns(len(pairs)), pairs):
        c.metric(title, value)


def trajectory():
    fig = go.Figure()
    for label, temps, color in [
        ("Outdoor", w["outdoor"] + [w["outdoor"][-1]], "#829ab7"),
        ("Baseline", base["temps"], "#52dff0"),
        ("With plan", best["temps"], "#ffaf54"),
    ]:
        fig.add_scatter(
            x=w["times"],
            y=temps,
            name=label,
            mode="lines" if label == "Outdoor" else "lines+markers",
            line=dict(
                color=color,
                width=2.7,
                dash="dot" if label == "Outdoor" else "solid",
                shape="hv" if label == "Outdoor" else "linear",
            ),
            marker_size=5,
            hovertemplate="%{y:.2f} °C",
        )
    fig.add_hline(
        y=h["reference"],
        line_dash="dash",
        line_color="#46617b",
        annotation_text="Reference",
    )
    fig.update_layout(
        height=260,
        margin=dict(l=0, r=10, t=10, b=0),
        hovermode="x unified",
        template="plotly_dark",
        yaxis=dict(
            title="Temperature (°C)",
            gridcolor="#21384c",
            showticklabels=True,
            automargin=True,
            tickfont_color="#c3d8ed",
        ),
        xaxis=dict(
            tickformat="%H:%M", title="Local time · IST", gridcolor="#21384c", nticks=7
        ),
        legend=dict(orientation="h", y=-0.25),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font_color="#c3d8ed",
    )
    st.plotly_chart(fig, theme=None, config={"displayModeBar": False})


def plan():
    st.html('<div class="eyebrow">RECOMMENDED PLAN</div>')
    st.html(f'<div class="warm">{names(best["ids"])}</div>')
    st.write(f"₹{cost:,} proposed · ₹{h['budget'] - cost:,} left")
    st.write(
        f"**{gain:.2f} °C·h** less cold exposure · minimum changes by **{delta:+.2f} °C**"
    )
    for i in best["ids"]:
        st.caption(ITEMS[i]["note"])
    if not cost:
        st.caption("No affordable package improves this analytical score.")


def thermal(interactive=False):
    worst = max(range(13), key=lambda t: base["temps"][t] - out[min(t, 11)])
    if interactive:
        scenario = st.segmented_control(
            "Thermal layer",
            ["Baseline", "Optimized"],
            default="Optimized",
            selection_mode="single",
            required=True,
        )
        index = st.select_slider(
            "Hour · IST",
            options=list(range(13)),
            value=worst,
            format_func=lambda i: w["times"][i][-5:],
        )
    else:
        index = worst
        scenario = "Optimized"
    active = base if scenario == "Baseline" else best
    svg = thermal_svg(active, (base, best), out, index)
    st.image(svg, width="stretch")
    st.html('<div class="scale">Lower flow <i></i> Higher flow · |W|</div>')
    if interactive:
        st.html(
            f"""<div class="purchase"><span>{w["times"][index][-5:]} · Baseline {base["temps"][index]:.2f} °C</span><b>Optimized {best["temps"][index]:.2f} °C</b></div>"""
        )
        st.caption(
            "Modeled heat flow, not sensor data. Positive watts leave the room. At 06:00 the last outdoor value is held."
        )
    else:
        st.caption(
            f"Optimized room at {w['times'][index][-5:]} IST · peak baseline heat loss"
        )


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
        marker=dict(color="#7494b7", size=8),
        name="Packages",
        text=[names(r["ids"]) for r in rows],
        hovertemplate="%{text}<br>₹%{x:,} · %{y:.2f} °C·h avoided<extra></extra>",
    )
    fig.add_scatter(
        x=x + [limit],
        y=y + [y[-1]],
        mode="lines",
        line=dict(shape="hv", color="#59e2ee", width=2),
        name="Best by budget",
        hovertemplate="₹%{x:,} cap · %{y:.2f} °C·h<extra></extra>",
    )
    fig.add_vline(x=h["budget"], line_dash="dot", line_color="#ffb866")
    fig.add_scatter(
        x=[cost],
        y=[gain],
        mode="markers",
        name="Selected",
        marker=dict(size=13, color="#ffb866", symbol="diamond"),
        hovertemplate="₹%{x:,} spent · %{y:.2f} °C·h<extra></extra>",
    )
    fig.update_layout(
        height=285,
        margin=dict(l=0, r=12, t=12, b=0),
        template="plotly_dark",
        xaxis=dict(title="Budget or spend (₹)", gridcolor="#223c51"),
        yaxis=dict(title="Avoided °C·h", gridcolor="#223c51"),
        legend=dict(orientation="h", y=-0.25),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font_color="#c3d8ed",
    )
    st.plotly_chart(fig, theme=None, config={"displayModeBar": False})
    st.caption(
        f"{len(res['alternatives'])} feasible at your cap · {len(rows)} across all costs. Dotted line marks your cap. Local sensitivity analysis."
    )


h = s.home
now = datetime.now(IST)
w = weather(h["city"], s.live, (now.date(), now.hour >= 18))
out = w["outdoor"]
run_key = (tuple(h.items()), tuple(out))
if s.cloud and s.get("remote_key") != run_key:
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
    emblem, wordmark = st.columns([1, 3], vertical_alignment="center")
    emblem.image("assets/mark.svg", width=48)
    wordmark.html(
        '<div class="brand">Cryonexis</div><div class="eyebrow">THERMAL TWIN AI</div>'
    )
    st.divider()
    for i, (label, icon) in enumerate(zip(pages, icons)):
        st.button(
            label,
            icon=f":material/{icon}:",
            width="stretch",
            type="primary" if i == s.page else "secondary",
            on_click=go_to,
            args=(i,),
        )
    st.divider()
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
    st.divider()
    st.html('<div class="eyebrow">Active household</div>')
    st.write(
        f"**{s.profile}**  \n{h['length']:g} × {h['width']:g} m · {h['people']} occupants"
    )
    st.caption(f"{h['wall']} · {h['roof']} · {h['draft']} drafts")
    st.caption("Cryonexis  /  Piyush Bhor")

context = (
    "Community sample"
    if s.page == 4
    else h["city"] + " · " + w["times"][0][:10] + " · 18:00 – 06:00 IST"
)
heading = "Overnight outlook" if s.page == 0 else pages[s.page]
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
    else "Lambda untested this session"
)
st.html(f"""<div class="headline"><div><div class="eyebrow">{context}</div><b>{heading}</b></div>
<div class="status"><span class="{"demo" if "Simulated" in weather_label else "online"}">{weather_label}</span>
<span class="{"online" if compute == "AWS Lambda" else ""}">{compute}</span>
<span class="{"online" if s.get("test_ok") else "demo"}">{status}</span></div></div>""")
if "unavailable" in w["source"] and s.page != 4:
    st.warning("Forecast unavailable. Using simulated winter data.")
if s.page == 0:
    st.html(summary(base, best, out, res["sensitivity"]))
    a, b = st.columns([1.25, 1])
    with a, st.container(border=True, key="panelhouse"):
        st.subheader(
            "Thermal twin",
            help="Hourly heat flow through each component equals conductance multiplied by the indoor–outdoor temperature difference.",
        )
        thermal()
    with b, st.container(border=True, key="panelbudget"):
        st.subheader(
            "Intervention budget",
            help="Choose a maximum spend. We rerun the model for each compatible package within your limit.",
        )
        budget()
        st.html(
            f'<div class="eyebrow">Best of {len(res["alternatives"])} feasible packages</div>'
            + basket(best, h["budget"])
        )
        st.button(
            "Compare strategies",
            type="primary",
            on_click=go_to,
            args=(3,),
            width="stretch",
            icon=":material/tune:",
        )
    st.html(strategies(res))
    with st.container(border=True, key="panelcurve"):
        st.subheader(
            "Overnight temperatures",
            help="Degree-hours add up the hourly shortfall below your reference. This is an analytical comparison only.",
        )
        trajectory()
    if s.live and w["humidity"] is not None:
        st.caption(
            f"18:00 humidity {w['humidity']}% · wind {w['wind'] if w['wind'] is not None else '—'} km/h"
        )
    st.caption(
        "Compare a single room over one winter night. The sensitivity range scales heat loss by ±20%."
    )
elif s.page == 1:
    st.html('<div class="eyebrow">Quick start · synthetic rooms</div>')
    for i, c in enumerate(st.columns(3)):
        item = HOMES[i]
        c.button(
            item["city"] + " · " + item["wall"],
            on_click=load,
            args=(i,),
            width="stretch",
        )
    with st.form(f"assessment{s.revision}"):
        new = {}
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
        for group in [
            ("city", "people", "budget"),
            ("length", "width", "height"),
            ("wall", "roof", "insulation"),
            ("window", "glazing", "door"),
            ("draft", "initial", "reference"),
        ]:
            for col, k in zip(st.columns(3), group):
                if k in OPTIONS:
                    opts = list(OPTIONS[k])
                    new[k] = col.selectbox(
                        k.title(),
                        opts,
                        index=opts.index(h[k]),
                        help={
                            "draft": "Air changes per hour. Low 0.6, medium 1.2, high 2.4.",
                            "glazing": "Window construction changes the rate of conductive loss.",
                            "insulation": "Adjusts heat transfer through walls and roof.",
                        }.get(k),
                    )
                else:
                    lo, hi = LIMITS[k]
                    new[k] = col.number_input(
                        labels[k],
                        lo,
                        hi,
                        type(lo)(h[k]),
                        step=1 if type(lo) == int else 0.1,
                        help={
                            "reference": "Analytical comparison benchmark only.",
                            "initial": "Indoor temperature at 18:00 IST.",
                        }.get(k),
                    )
        live = st.checkbox(
            "Use Open-Meteo for the next overnight forecast", value=s.live
        )
        if st.form_submit_button("Run assessment", type="primary"):
            try:
                validate(new, DEMO)
            except ValueError as exc:
                st.error(str(exc))
            else:
                s.home, s.live, s.profile = new, live, "Custom · " + new["city"]
                s.pop("cap", None)
                s.revision += 1
                s.page = 2
                st.rerun()
elif s.page == 2:
    a, b = st.columns([1.25, 1])
    with a, st.container(border=True, key="panelhour"):
        thermal(True)
    with b, st.container(border=True, key="panelcompare"):
        st.subheader(
            "Heat loss by component",
            help="W/K is watts of heat flow per degree of temperature difference.",
        )
        st.caption("Conductance · W/K")
        st.bar_chart(
            pd.DataFrame({"Baseline": base["losses"], "With plan": best["losses"]}),
            stack=False,
            color=["#52dff0", "#ffaf54"],
            height=230,
            horizontal=True,
        )
        st.subheader("Change spending limit")
        budget()
        st.write(f"**{names(best['ids'])}** · ₹{cost:,}")
    st.html(strategies(res))
    trajectory()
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
    st.button("Adjust budget", on_click=go_to, args=(3,))
elif s.page == 3:
    control, ref = st.columns([3, 1], vertical_alignment="center")
    with control:
        st.caption("Spending limit · INR")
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
    for column, amount in zip(st.columns(4), (0, 1500, 4200, 8000)):
        column.button(
            f"₹{amount:,}", on_click=set_budget, args=(amount,), width="stretch"
        )
    metrics(
        ("Plan cost", f"₹{cost:,}"),
        ("Minimum", f"{best['minimum']:.2f} °C"),
        ("Cold avoided", f"{gain:.2f} °C·h"),
        ("°C·h per ₹", f"{gain / cost:.5f}" if cost else "—"),
    )
    st.html(strategies(res))
    a, b = st.columns([1.65, 1])
    with a, st.container(border=True, key="panelopportunity"):
        st.subheader(
            "Cost and thermal benefit",
            help="Each step marks the cheapest budget that unlocks a better outcome.",
        )
        opportunity()
    with b, st.container(border=True, key="panelrecommend"):
        plan()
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
    if os.getenv("CRYONEXIS_BEDROCK_MODEL") and st.button(
        "Prioritize facts with Bedrock · may incur charges"
    ):
        try:
            facts = order_facts(facts)
            source = "Local facts prioritized by Amazon Bedrock"
        except Exception:
            st.warning("Bedrock unavailable or invalid response. Using local order.")
    st.subheader("Why this package?")
    st.caption(source)
    for fact in facts:
        st.write("• " + fact)
    trajectory()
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
    st.caption(
        "Synthetic households · same simulated winter night · individual spending limits replaced by one shared fund"
    )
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
    with a, st.container(border=True, key="panelpool"):
        st.subheader("Shared fund")
        st.progress(
            spent / pool if pool else 0.0,
            text=f"₹{spent:,} allocated · ₹{pool - spent:,} remaining",
        )
        st.subheader("Aggregate cold exposure")
        st.html(f'<div class="warm">{before:.2f} → {after:.2f} °C·h</div>')
        st.caption(f"{percent(before, after):.1f}% reduction across {len(rows)} homes")
    with b, st.container(border=True, key="panelhomes"):
        st.subheader("Exposure avoided by household · °C·h")
        st.bar_chart(
            table["Avoided °C·h"], color="#ffaf54", height=170, horizontal=True
        )
    st.dataframe(table, width="stretch")
    st.write(
        "Multiple-choice knapsack compares one package per home, including no action, to maximize total avoided degree-hours. Equal totals favor lower spend. A shared pool replaces individual caps."
    )
    st.caption(
        "This can exclude expensive homes. It gives no priority for household size, vulnerability or geography. Review allocation with community representatives before use."
    )
elif s.page == 5:
    st.html('<div class="eyebrow">Private compute · Mumbai</div>')
    metrics(
        ("Execution", mode),
        ("Region", "ap-south-1"),
        (
            "Verification",
            "Matched"
            if s.get("test_ok")
            else "Pending"
            if "test_ok" not in s
            else "Failed",
        ),
    )
    st.code(
        "Streamlit → Boto3 / signed Invoke → Lambda → simulation + optimizer\n          ↳ local Python engine → cross-check or fallback"
    )

    if s.get("remote"):
        rr = s.remote["best"]
        with st.container(border=True, key="panelresult"):
            st.html(
                f'<div class="eyebrow">Last verified response · {s.verified}</div><div class="warm">{names(rr["ids"])}</div>'
            )
            st.write(
                f"₹{rr['cost']:,} proposed · {rr['cdh']:.3f} °C·h · {rr['minimum']:.2f} °C minimum · {len(s.remote['alternatives'])} packages"
            )
            if s.remote_key != run_key:
                st.caption(
                    "This result belongs to earlier inputs. Test again to verify the current household."
                )
    else:
        st.caption("No signed invocation in this browser session.")
    st.caption(
        "Bedrock · "
        + (
            "model configured, access unverified"
            if os.getenv("CRYONEXIS_BEDROCK_MODEL")
            else "unconfigured · local explanations"
        )
    )
    st.info(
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
    st.html(strategies(res))
    with st.container(border=True, key="panelreport"):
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
    with left, st.container(border=True, key="panelbalance"):
        st.subheader("Single-zone energy balance")
        st.latex(r"C\,dT/dt = H(T_{out}-T)+65N")
        st.write(
            "C is effective thermal capacity. H combines material and air losses. N is occupancy. We solve each hourly interval analytically."
        )
        st.caption(ASSUMPTIONS)
    with right, st.container(border=True, key="panelobjective"):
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
