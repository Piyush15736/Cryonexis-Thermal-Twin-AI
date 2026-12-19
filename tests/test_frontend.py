"""Offline workflow checks. Never call AWS or external AI services."""

from streamlit.testing.v1 import AppTest
from core.model import HOMES
from core.weather import DEMO
from core.optimizer import solve
from core.visuals import scene, impact


def click(app, label):
    next(b for b in app.button if b.label == label).click().run()
    assert not app.exception


def test_wizard_keeps_draft_before_submission():
    app = AppTest.from_file("../app.py", default_timeout=30).run()
    click(app, "Start Assessment")
    next(w for w in app.number_input if w.label == "Occupants").set_value(6)
    click(app, "Next · Building fabric")
    assert app.session_state.step == 1
    next(w for w in app.selectbox if w.label == "Wall").select("Stone")
    click(app, "Next · Night settings")
    assert app.session_state.step == 2
    assert app.session_state.home == HOMES[0]
    click(app, "01  Room")
    assert next(w for w in app.number_input if w.label == "Occupants").value == 6
    click(app, "03  Night")
    click(app, "Run assessment")
    assert app.session_state.home["people"] == 6
    assert app.session_state.home["wall"] == "Stone"


def test_next_budget_and_reset():
    app = AppTest.from_file("../app.py", default_timeout=30).run()
    click(app, "Compare strategies")
    click(app, "₹4,200")
    click(app, "Preview ₹4,650 budget")
    assert app.session_state.home["budget"] == 4650
    assert app.metric[0].value == "₹4,650"
    click(app, "Load Demo Scenario")
    assert app.session_state.home == HOMES[0]


def test_overlay_accessibility_and_warm_night():
    r = solve(HOMES[0], DEMO)
    svg = scene(r["best"], (r["base"], r["best"]), DEMO, 12)
    assert "Walls 119.0 watts" in svg and "119.0 W" in svg
    assert "Outside" in svg and "5.0 °C" in svg
    warm = solve(HOMES[0], [25] * 12)
    assert "No baseline deficit" in impact(warm["base"], warm["best"])
