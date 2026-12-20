import xml.etree.ElementTree as ET
import pytest
from streamlit.testing.v1 import AppTest
from core.model import HOMES
from core.optimizer import solve
from core.weather import DEMO
from core.insights import frontier, percent, snapshot
from core.visuals import thermal_svg
from core import cloud


@pytest.mark.parametrize("h", HOMES)
def test_every_threshold(h):
    rows, winners = frontier(h, DEMO)
    assert winners[0]["cost"] == 0
    assert all(
        a["cost"] < b["cost"] and a["cdh"] > b["cdh"]
        for a, b in zip(winners, winners[1:])
    )
    for budget in {r["cost"] for r in rows}:
        selected = [r for r in winners if r["cost"] <= budget][-1]
        assert selected == solve(dict(h, budget=budget), DEMO)["best"]


def test_heat_flow_and_svg():
    res = solve(HOMES[0], DEMO)
    base, best = res["base"], res["best"]
    for index in range(13):
        for r in (base, best):
            indoor, outdoor, loss = snapshot(r, DEMO, index)
            assert outdoor == DEMO[min(11, index)]
            assert sum(loss.values()) == pytest.approx(
                sum(r["losses"].values()) * (indoor - outdoor)
            )
            svg = thermal_svg(r, (base, best), DEMO, index)
            ET.fromstring(svg)
            assert all(f"{v:.1f} W" in svg for v in loss.values())
    with pytest.raises(ValueError):
        snapshot(base, DEMO, 13)
    assert snapshot(base, [25] * 12, 0)[2]["Walls"] < 0
    assert percent(0, 0) is None
    assert percent(80, 60) == 25


def click(app, label):
    next(b for b in app.button if b.label == label).click().run()
    assert not app.exception


def test_form_and_presets():
    app = AppTest.from_file("../app.py", default_timeout=30).run()
    for h in HOMES:
        click(app, "Start Assessment")
        click(app, h["city"] + " · " + h["wall"])
        assert app.session_state.home == h
    click(app, "Household Assessment")
    for widget in app.selectbox:
        widget.select(widget.options[-1])
    for widget in app.number_input:
        widget.set_value(widget.min)
    next(w for w in app.number_input if "Window" in w.label).set_value(30.0)
    click(app, "Run assessment")
    assert app.error
    next(w for w in app.number_input if "Window" in w.label).set_value(0.0)
    click(app, "Run assessment")
    assert app.session_state.page == 2
    click(app, "Adjust budget")
    for budget in (0, 1500, 4200, 8000):
        click(app, f"₹{budget:,}")
        assert app.session_state.home["budget"] == budget
    app.number_input[0].set_value(21.0).run()
    assert app.session_state.home["reference"] == 21
    assert len(app.get("plotly_chart")) == 2
    click(app, "Community Impact")
    for pool in (0, 30000):
        app.slider[0].set_value(pool).run()
        assert not app.exception
    click(app, "Load Demo Scenario")
    assert app.session_state.home == HOMES[0]


def test_cloud_session_and_fallback(monkeypatch):
    monkeypatch.setenv("CRYONEXIS_PRIVATE_AWS", "1")
    calls = []

    def stub(h, out):
        calls.append(h["budget"])
        if len(calls) > 1:
            raise RuntimeError("private detail")
        return solve(h, out)

    monkeypatch.setattr(cloud, "invoke", stub)
    app = AppTest.from_file("../app.py", default_timeout=30).run()
    click(app, "AWS Integration")
    click(app, "Test AWS Connection")
    click(app, "Use Lambda for household changes")
    click(app, "Overview")
    assert app.session_state.cloud and len(calls) == 1
    app.slider[0].set_value(4200).run()
    assert app.warning and not app.session_state.cloud
    assert not app.session_state.test_ok
    assert "private detail" not in app.warning[0].value
    click(app, "AWS Integration")
    click(app, "Test AWS Connection")
    assert app.error and not app.session_state.cloud


def test_public_session_cannot_enable_aws(monkeypatch):
    monkeypatch.delenv("CRYONEXIS_PRIVATE_AWS", raising=False)
    monkeypatch.setenv("CRYONEXIS_BEDROCK_MODEL", "unused")
    calls = []
    monkeypatch.setattr(cloud, "invoke", lambda *args: calls.append("lambda"))
    monkeypatch.setattr(cloud, "order_facts", lambda *args: calls.append("bedrock"))
    app = AppTest.from_file("../app.py", default_timeout=30).run()
    app.session_state.cloud = True
    app.session_state.test_ok = True
    app.query_params["CRYONEXIS_PRIVATE_AWS"] = "1"
    click(app, "AWS Integration")
    assert not app.session_state.cloud
    assert not any("Lambda" in b.label or "Connection" in b.label for b in app.button)
    assert any("Archived verification" in h.value for h in app.subheader)
    click(app, "Intervention Optimizer")
    click(app, "₹4,200")
    assert app.metric[0].value == "₹4,050"
    assert not any("Bedrock" in b.label for b in app.button)
    assert not calls
