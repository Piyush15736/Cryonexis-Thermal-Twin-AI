import os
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
st.html("""<style>
.stApp{background:radial-gradient(ellipse at 80% 0%,#10263e,transparent 55%),#081321}
[data-testid=stHeader]{background:transparent}
[data-testid=stAppDeployButton]{display:none}
button[kind=primary] p{color:#082036;font-weight:700}
[data-testid=stSidebar] button[kind=primary] p{color:#6af0ff}
.block-container{padding-top:2.8rem;max-width:1450px}
[data-testid=stSidebar]{background:#0a192a;border-right:1px solid #1e354c}
[data-testid=stSidebar] [data-testid=stSidebarContent]{padding-top:0}
[data-testid=stSidebar] button{justify-content:flex-start;border:0;padding:.65rem .9rem}
[data-testid=stSidebar] button[kind=secondary]{background:transparent;color:#c0d3e7}
[data-testid=stSidebar] button:hover{background:#16354b;color:#51e2ee}
[data-testid=stSidebar] button[kind=primary]{background:#13364b;color:#6af0ff}
[data-testid=stMetric]{background:linear-gradient(115deg,#11273c,#0d2035);border:1px solid #233c54;border-radius:15px;padding:16px}
[data-testid=stMetricLabel] p{color:#b7cce0}
[data-testid=stMetricValue]{font-weight:600;letter-spacing:-1px;font-size:clamp(1.35rem,2.1vw,2rem)}
h1,h2,h3{letter-spacing:-.035em}
h1{font-size:clamp(1.8rem,3.4vw,3rem);line-height:1.1}
[data-testid=stVerticalBlockBorderWrapper]{border-color:#253c52;border-radius:16px}
.eyebrow{font-size:.75rem;letter-spacing:.16em;font-weight:700;color:#63ddea}
.brand{display:flex;align-items:center;gap:10px;font-size:1.32rem;font-weight:750;letter-spacing:-.03em}
.brand svg{width:42px}.warm{color:#ffb363;font-weight:650;font-size:1.25rem}
</style>""")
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


@st.cache_data(ttl=1800, show_spinner=False)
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
        height=340,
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


def comparison():
    st.table(
        pd.DataFrame(
            [
                {
                    "Strategy": label,
                    "Package": names(r["ids"]),
                    "INR": r["cost"],
                    "Min °C": round(r["minimum"], 2),
                    "Mean °C": round(r["average"], 2),
                    "Cold °C·h": round(r["cdh"], 2),
                }
                for label, r in [
                    ("Baseline", base),
                    ("Cheapest first", res["greedy"]),
                    ("Cryonexis", best),
                ]
            ]
        ).set_index("Strategy")
    )


def schematic():
    st.image("assets/twin.svg", width="stretch")


h = s.home
now = datetime.now(IST)
w = weather(h["city"], s.live, (now.date(), now.hour >= 18))
out = w["outdoor"]
run_key = (tuple(h.items()), tuple(out))
if s.cloud and s.get("remote_key") != run_key:
    try:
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
    st.caption("ACTIVE HOUSEHOLD")
    st.write(
        f"**{s.profile}**  \n{h['length']:g} × {h['width']:g} m · {h['people']} occupants"
    )
    st.caption(
        f"{mode} · "
        + ("Lambda verified " + s.verified if s.get("verified") else "AWS unverified")
    )
    st.caption("Cryonexis  /  Piyush Bhor")

st.html(
    f'<div class="eyebrow">{h["city"].upper()} &nbsp; / &nbsp; {w["times"][0][:10]} &nbsp; / &nbsp; 18:00 – 06:00 IST</div>'
)
if "unavailable" in w["source"]:
    st.warning("Forecast unavailable. Using simulated winter data.")
if s.page != 0:
    st.title(pages[s.page])
    st.caption(f"{s.profile}  ·  {w['source']}  ·  {mode} household run")
if s.page == 0:
    left, right = st.columns([1.55, 1], vertical_alignment="center")
    with left:
        st.title("Overnight cold exposure")
        st.write("Predict the cold. Protect the vulnerable. Optimize every rupee.")
        st.caption(
            "Estimate indoor temperatures and find the home improvements that reduce cold exposure most within budget."
        )
        actions = st.columns(2)
        actions[0].button(
            "Start Assessment",
            type="primary",
            on_click=go_to,
            args=(1,),
            width="stretch",
        )
        actions[1].button("Load Demo Scenario", on_click=load, width="stretch")
    with right:
        schematic()
    st.markdown(
        f"**{w['source']}** &nbsp; · &nbsp; {mode} simulation &nbsp; · &nbsp; {h['wall']} walls / {h['roof'].lower()} roof / {h['draft'].lower()} drafts"
    )
    metrics(
        ("Outdoor low", f"{min(out):.1f} °C"),
        ("Indoor low", f"{base['minimum']:.2f} °C"),
        ("Baseline cold", f"{base['cdh']:.2f} °C·h"),
        ("With plan", f"{best['cdh']:.2f} °C·h"),
    )
    left, right = st.columns([1.65, 1])
    with left, st.container(border=True):
        st.subheader("Overnight temperatures")
        trajectory()
    with right, st.container(border=True):
        budget()
        plan()
        st.button("Compare strategies", on_click=go_to, args=(3,), width="stretch")
    if s.live and w["humidity"] is not None:
        st.caption(
            f"18:00 humidity {w['humidity']}% · wind {w['wind'] if w['wind'] is not None else '—'} km/h"
        )
elif s.page == 1:
    st.write("Start with a synthetic home or adjust the current room.")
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
                    new[k] = col.selectbox(k.title(), opts, index=opts.index(h[k]))
                else:
                    lo, hi = LIMITS[k]
                    new[k] = col.number_input(
                        labels[k],
                        lo,
                        hi,
                        type(lo)(h[k]),
                        step=1 if type(lo) == int else 0.1,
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
    a, b = st.columns([1, 1.3], vertical_alignment="center")
    with a:
        schematic()
    with b:
        st.subheader("Heat loss by component")
        st.caption(
            "Conductance in W/K · heat lost per degree of indoor–outdoor difference"
        )
        st.bar_chart(
            pd.DataFrame({"Baseline": base["losses"], "With plan": best["losses"]}),
            stack=False,
            color=["#52dff0", "#ffaf54"],
            height=235,
            horizontal=True,
        )
    plan()
    trajectory()
    comparison()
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
    for column, amount in zip(st.columns(4), (0, 1500, 4200, 8000)):
        column.button(f"₹{amount:,}", on_click=set_budget, args=(amount,), width="stretch")
    budget()
    metrics(
        ("Plan cost", f"₹{cost:,}"),
        ("Minimum", f"{best['minimum']:.2f} °C"),
        ("Cold avoided", f"{gain:.2f} °C·h"),
        ("°C·h per ₹", f"{gain / cost:.5f}" if cost else "—"),
    )
    with st.container(border=True):
        plan()
    comparison()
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
    st.info("Synthetic households · same simulated winter night · local allocation")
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
    st.table(table)
    st.bar_chart(table["Avoided °C·h"], color="#ffaf54")
    st.write(
        "Multiple-choice knapsack compares one package per home, including no action, to maximize total avoided degree-hours. Equal totals favor lower spend. A shared pool replaces individual caps."
    )
    st.caption(
        "This can exclude expensive homes. It gives no priority for household size, vulnerability or geography. Review allocation with community representatives before use."
    )
elif s.page == 5:
    st.subheader("Private compute")
    st.code(
        "Streamlit → Boto3 / signed Invoke → Lambda → simulation + optimizer\n          ↳ local Python engine → cross-check or fallback"
    )
    st.write("Current household execution **" + mode + "**")
    st.write("Last verified invocation", s.get("verified", "None this session"))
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
    if s.get("remote"):
        rr = s.remote["best"]
        st.write(
            f"Last verified output · {names(rr['ids'])} · ₹{rr['cost']} · {rr['cdh']:.3f} °C·h"
        )
    if s.get("test_ok"):
        if st.button(
            "Switch to local" if s.cloud else "Use Lambda for household changes"
        ):
            s.cloud = not s.cloud
            st.rerun()
elif s.page == 6:
    plan()
    comparison()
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
    st.write(ASSUMPTIONS)
    st.latex(r"C\,dT/dt = H(T_{out}-T)+65N")
    st.write(
        "The engine solves each hour analytically. H sums area × U and air exchange. Trapezoidal integration of hourly deficits gives cold degree-hours."
    )
    st.json(
        {
            "Wall U (W/m²K)": WALL,
            "Roof U": ROOF,
            "Window U": GLASS,
            "Wall and roof multiplier": INS,
            "Air changes per hour": ACH,
            "Loose door extra ACH": 0.5,
            "Room capacity J/K": base["capacity"],
        },
        expanded=True,
    )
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
