import requests

CODIGOS_TIEMPO = {
    0: "despejado", 1: "casi despejado", 2: "parcialmente nublado", 3: "nublado",
    45: "niebla", 48: "niebla con escarcha", 51: "llovizna débil", 53: "llovizna",
    55: "llovizna intensa", 61: "lluvia débil", 63: "lluvia", 65: "lluvia fuerte",
    71: "nieve débil", 73: "nieve", 75: "nieve fuerte", 80: "chubascos débiles",
    81: "chubascos", 82: "chubascos fuertes", 95: "tormenta",
}


def obtener_tiempo(ciudad: str) -> dict:
    """Devuelve el tiempo actual y las máximas/mínimas de hoy para una ciudad."""
    # a) Geocodificar: nombre de ciudad -> latitud/longitud
    geo = requests.get(
        "https://geocoding-api.open-meteo.com/v1/search",
        params={"name": ciudad, "count": 1, "language": "es"},
        timeout=10,
    ).json()
    if not geo.get("results"):
        return {"error": f"No encuentro la ciudad '{ciudad}'"}
    lugar = geo["results"][0]

    # b) Pedir el tiempo
    datos = requests.get(
        "https://api.open-meteo.com/v1/forecast",
        params={
            "latitude": lugar["latitude"],
            "longitude": lugar["longitude"],
            "current": "temperature_2m,weather_code,wind_speed_10m",
            "daily": "temperature_2m_max,temperature_2m_min,precipitation_probability_max",
            "timezone": "auto",
            "forecast_days": 1,
        },
        timeout=10,
    ).json()

    actual, hoy = datos["current"], datos["daily"]
    return {
        "ciudad": lugar["name"],
        "pais": lugar.get("country"),
        "temperatura_actual_C": actual["temperature_2m"],
        "estado": CODIGOS_TIEMPO.get(actual["weather_code"], "desconocido"),
        "viento_kmh": actual["wind_speed_10m"],
        "max_hoy_C": hoy["temperature_2m_max"][0],
        "min_hoy_C": hoy["temperature_2m_min"][0],
        "prob_lluvia_pct": hoy["precipitation_probability_max"][0],
    }