from datetime import datetime, timedelta, timezone

import requests

from .model import CITIES, HOMES, validate

IST = timezone(timedelta(hours=5, minutes=30))
DEMO = [12, 11, 10, 9, 8, 7, 6, 5, 5, 4, 4, 5]


def forecast(city, live=False, now=None):
    now = now or datetime.now(IST)
    start = now.replace(hour=18, minute=0, second=0, microsecond=0)
    if start < now:
        start += timedelta(days=1)
    labels = [
        (start + timedelta(hours=i)).strftime("%Y-%m-%dT%H:%M") for i in range(13)
    ]
    if live:
        try:
            lat, lon = CITIES[city]
            response = requests.get(
                "https://api.open-meteo.com/v1/forecast",
                params=dict(
                    latitude=lat,
                    longitude=lon,
                    timezone="Asia/Kolkata",
                    forecast_days=3,
                    hourly="temperature_2m,relative_humidity_2m,wind_speed_10m",
                ),
                timeout=(3, 5),
            )
            response.raise_for_status()
            data = response.json()["hourly"]
            indices = [data["time"].index(t) for t in labels[:-1]]
            temps = [data["temperature_2m"][i] for i in indices]
            validate(HOMES[0], temps)

            def reading(key, maximum):
                value = data.get(key, [None] * 72)[indices[0]]
                return (
                    value
                    if type(value) in (float, int) and 0 <= value <= maximum
                    else None
                )

            return dict(
                source="Open-Meteo forecast",
                times=labels,
                outdoor=temps,
                humidity=reading("relative_humidity_2m", 100),
                wind=reading("wind_speed_10m", 500),
            )
        except (
            requests.RequestException,
            KeyError,
            ValueError,
            IndexError,
            TypeError,
            AttributeError,
        ):
            pass
    return dict(
        source="Simulated · forecast unavailable"
        if live
        else "Simulated · winter demo",
        times=labels,
        outdoor=DEMO,
        humidity=None,
        wind=None,
    )
