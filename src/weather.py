import requests

URL = "https://api.open-meteo.com/v1/forecast"
UFA = {"latitude": 54.74, "longitude": 55.97}


def get_sport_tip():
    """Совет для спортивных привычек по текущей погоде в Уфе."""
    try:
        response = requests.get(
            URL,
            params={**UFA, "current": "temperature_2m,precipitation"},
            timeout=5,
        )
        response.raise_for_status()
        current = response.json()["current"]
        temp = current["temperature_2m"]
        rain = current["precipitation"]
    except (requests.RequestException, KeyError, ValueError):
        return ""

    if rain > 0 or temp < -15 or temp > 30:
        advice = "лучше потренироваться дома 🏠"
    else:
        advice = "можно тренироваться на улице 🏃"

    return f"🌤 В Уфе {temp}°C, {advice}"
