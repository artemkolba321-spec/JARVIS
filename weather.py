"""OpenWeatherMap client and local credential storage for Jarvis."""
from __future__ import annotations

import json
import logging
import os
from pathlib import Path

import requests

log = logging.getLogger("buddy.weather")
API_URL = "https://api.openweathermap.org/data/2.5/weather"


def secrets_path() -> Path:
    """Return a per-user config path outside the repository."""
    if os.name == "nt":
        root = Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming"))
        return root / "Jarvis" / "secrets.json"
    if config_home := os.environ.get("XDG_CONFIG_HOME"):
        root = Path(config_home).expanduser()
    elif __import__("sys").platform == "darwin":
        root = Path.home() / "Library" / "Application Support"
    else:
        root = Path.home() / ".config"
    return root / "jarvis" / "secrets.json"


def load_api_key() -> str:
    """Load the saved key from the same per-user store used by the settings UI."""
    path = secrets_path()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return ""
    except (OSError, ValueError):
        log.warning("Could not read Jarvis secret store at %s", path)
        return ""
    return str(data.get("openweathermap_api_key", "")).strip() if isinstance(data, dict) else ""


def save_api_key(api_key: str) -> None:
    """Save the API key with owner-only permissions where supported."""
    path = secrets_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    data = {}
    if path.exists():
        try:
            loaded = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                data = loaded
        except (OSError, ValueError):
            log.warning("Replacing unreadable Jarvis secret store")
    if api_key.strip():
        data["openweathermap_api_key"] = api_key.strip()
    else:
        data.pop("openweathermap_api_key", None)
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    try:
        os.chmod(temp, 0o600)
    except OSError:
        pass
    temp.replace(path)
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass


def get_current_weather(city: str, api_key: str, units: str = "imperial") -> dict:
    """Fetch current weather and return actionable, secret-safe errors."""
    city = str(city).strip()
    api_key = str(api_key).strip()
    if not city:
        raise ValueError("Укажи город в настройках погоды JARVIS.")
    if not api_key:
        raise ValueError("API-ключ не найден в локальных настройках JARVIS. Введи и сохрани его в настройках.")
    if units not in {"metric", "imperial"}:
        raise ValueError("Единицы температуры должны быть metric или imperial.")

    try:
        response = requests.get(
            API_URL,
            params={"q": city, "appid": api_key, "units": units, "lang": "ru"},
            timeout=(3.05, 10),
        )
    except requests.Timeout:
        raise RuntimeError("OpenWeatherMap не ответил вовремя. Проверь интернет и повтори запрос.") from None
    except requests.ConnectionError:
        raise RuntimeError("Не удалось подключиться к OpenWeatherMap. Проверь интернет-соединение.") from None
    except requests.RequestException:
        raise RuntimeError("Не удалось выполнить запрос к OpenWeatherMap. Попробуй позже.") from None

    if response.status_code == 401:
        raise RuntimeError(
            "OpenWeatherMap отклонил API-ключ. Проверь, что он скопирован полностью; "
            "если ключ создан недавно, подожди его активации и попробуй снова."
        )
    if response.status_code == 403:
        raise RuntimeError("OpenWeatherMap запретил запрос для этого ключа или тарифа. Проверь доступ API в аккаунте.")
    if response.status_code == 404:
        raise RuntimeError(f"OpenWeatherMap не нашёл город «{city}». Проверь название города в настройках.")
    if response.status_code == 429:
        raise RuntimeError("OpenWeatherMap временно ограничил запросы. Проверь лимит API и попробуй позже.")
    if response.status_code >= 500:
        raise RuntimeError("Сервис OpenWeatherMap временно недоступен. Попробуй позже.")
    if response.status_code >= 400:
        raise RuntimeError(f"OpenWeatherMap вернул ошибку HTTP {response.status_code}. Проверь настройки погоды.")

    try:
        payload = response.json()
    except ValueError:
        raise RuntimeError("OpenWeatherMap вернул некорректный ответ. Попробуй позже.") from None
    if not isinstance(payload, dict):
        raise RuntimeError("OpenWeatherMap вернул ответ неожиданного формата.")

    main = payload.get("main") or {}
    weather_items = payload.get("weather") or [{}]
    weather = weather_items[0] if isinstance(weather_items, list) and weather_items else {}
    wind = payload.get("wind") or {}
    try:
        temperature = float(main["temp"])
        feels_like = float(main.get("feels_like", temperature))
    except (KeyError, TypeError, ValueError):
        raise RuntimeError("В ответе OpenWeatherMap отсутствуют данные о температуре.") from None

    result = {
        "city": str(payload.get("name") or city),
        "country": str((payload.get("sys") or {}).get("country") or ""),
        "temperature": temperature,
        "feels_like": feels_like,
        "description": str(weather.get("description") or "unknown"),
        "wind_speed": float(wind.get("speed", 0)),
        "humidity": int(main.get("humidity", 0)),
        "units": units,
    }
    result["temperature_unit"] = "°F" if units == "imperial" else "°C"
    result["wind_unit"] = "mph" if units == "imperial" else "m/s"
    return result


def clothing_advice(weather: dict) -> str:
    """Produce a conservative, easy-to-speak clothing suggestion."""
    temp = weather["feels_like"]
    units = weather["units"]
    celsius = (temp - 32) * 5 / 9 if units == "imperial" else temp
    description = weather["description"].casefold()
    advice = []
    if celsius <= 0:
        advice.append("Надень тёплую зимнюю куртку, шапку и перчатки")
    elif celsius <= 9:
        advice.append("Лучше надеть тёплую куртку")
    elif celsius <= 16:
        advice.append("Возьми лёгкую куртку или свитер")
    elif celsius >= 27:
        advice.append("Выбирай лёгкую одежду")
    elif celsius >= 20:
        advice.append("Подойдёт лёгкая одежда")
    else:
        advice.append("Одевайся по сезону")
    if any(word in description for word in ("дожд", "морос", "гроза", "снег")):
        advice.append("Не забудь зонт или одежду по осадкам")
    if weather.get("wind_speed", 0) >= (20 if units == "imperial" else 9):
        advice.append("Также учти сильный ветер")
    return ". ".join(advice) + "."


def format_weather_report(weather: dict) -> str:
    city = weather["city"]
    country = weather.get("country")
    place = f"{city}, {country}" if country else city
    unit = weather["temperature_unit"]
    return (
        f"Сейчас в {place} {round(weather['temperature'])} {unit}, "
        f"по ощущениям {round(weather['feels_like'])} {unit}. "
        f"На улице {weather['description']}. "
        f"{clothing_advice(weather)}"
    )
