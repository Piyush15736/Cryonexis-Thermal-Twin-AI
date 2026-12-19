from streamlit.testing.v1 import AppTest

from core.model import HOMES
from core.optimizer import solve
from core.report import report
from core.weather import forecast


def test_session():
    a = AppTest.from_file("../app.py", default_timeout=30).run()

    def click(label):
        next(b for b in a.button if b.label == label).click().run()
        assert not a.exception

    assert not a.exception and a.get("plotly_chart")
    a.slider[0].set_value(4200).run()
    assert a.session_state.home["budget"] == 4200
    click("Compare strategies")
    assert a.metric[0].value == "₹4,050"
    click("₹0")
    assert a.metric[0].value == "₹0"
    click("₹4,200")
    assert a.metric[0].value == "₹4,050"
    click("Household Assessment")
    next(n for n in a.number_input if n.label == "Occupants").set_value(5)
    click("Run assessment")
    assert a.session_state.home["people"] == 5 and a.get("plotly_chart")
    for page in [
        "Community Impact",
        "AWS Integration",
        "Reports",
        "About and Methodology",
        "Overview",
    ]:
        click(page)
        if page == "Reports":
            assert len(a.get("download_button")) == 2
    click("Load Demo Scenario")
    assert a.session_state.home == HOMES[0]


def test_report():
    w = forecast("Delhi")
    csv, html = report(HOMES[0], w, solve(HOMES[0], w["outdoor"]), "Local")
    for content in (csv.decode(), html):
        assert (
            "1450" in content
            and "Simulated" in content
            and "Thermal curtains" in content
        )
        assert w["times"][-1] in content
