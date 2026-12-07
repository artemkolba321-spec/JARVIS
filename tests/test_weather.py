import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import requests

from weather import (
    clothing_advice,
    format_weather_report,
    get_current_weather,
    load_api_key,
    save_api_key,
)


class WeatherTests(unittest.TestCase):
    @patch("weather.requests.get")
    def test_fetch_uses_configured_city_and_fahrenheit(self, get):
        response = Mock()
        response.status_code = 200
        response.json.return_value = {
            "name": "Riga", "sys": {"country": "LV"},
            "main": {"temp": 34, "feels_like": 28, "humidity": 70},
            "weather": [{"description": "небольшой дождь"}], "wind": {"speed": 8},
        }
        get.return_value = response
        result = get_current_weather("Riga", "test-secret", "imperial")
        self.assertEqual(result["temperature_unit"], "°F")
        self.assertEqual(result["temperature"], 34)
        self.assertEqual(get.call_args.kwargs["params"]["q"], "Riga")
        self.assertEqual(get.call_args.kwargs["params"]["units"], "imperial")

    @patch("weather.secrets_path")
    def test_saved_key_can_be_loaded_by_weather_client(self, mocked_path):
        with tempfile.TemporaryDirectory() as directory:
            mocked_path.return_value = Path(directory) / "secrets.json"
            save_api_key("test-secret")
            self.assertEqual(load_api_key(), "test-secret")
            self.assertNotEqual(mocked_path.return_value.parent, Path.cwd())

    @patch("weather.requests.get")
    def test_401_explains_that_provider_rejected_key_without_leaking_it(self, get):
        response = Mock()
        response.status_code = 401
        get.return_value = response
        with self.assertRaisesRegex(RuntimeError, "отклонил API-ключ") as error:
            get_current_weather("Riga", "super-secret-value")
        self.assertNotIn("super-secret-value", str(error.exception))

    @patch("weather.requests.get")
    def test_404_explains_city_not_found(self, get):
        response = Mock()
        response.status_code = 404
        get.return_value = response
        with self.assertRaisesRegex(RuntimeError, "не нашёл город"):
            get_current_weather("Unknown City", "test-secret")

    @patch("weather.requests.get", side_effect=requests.Timeout)
    def test_timeout_has_safe_actionable_message(self, get):
        with self.assertRaisesRegex(RuntimeError, "не ответил вовремя"):
            get_current_weather("Riga", "test-secret")

    @patch("weather.requests.get", side_effect=requests.ConnectionError)
    def test_connection_error_does_not_expose_request_details(self, get):
        with self.assertRaisesRegex(RuntimeError, "подключиться к OpenWeatherMap"):
            get_current_weather("Riga", "test-secret")

    def test_missing_key_is_reported_before_network_request(self):
        with patch("weather.requests.get") as get:
            with self.assertRaisesRegex(ValueError, "API-ключ не найден"):
                get_current_weather("Riga", "")
            get.assert_not_called()

    def test_clothing_advice_mentions_rain_and_cold(self):
        advice = clothing_advice({
            "feels_like": 28, "units": "imperial",
            "description": "небольшой дождь", "wind_speed": 8,
        })
        self.assertIn("зимнюю куртку", advice)
        self.assertIn("зонт", advice)

    def test_report_contains_city_and_fahrenheit(self):
        report = format_weather_report({
            "city": "Riga", "country": "LV", "temperature": 34,
            "feels_like": 28, "description": "cloudy", "units": "imperial",
            "temperature_unit": "°F", "wind_speed": 5, "wind_unit": "mph",
        })
        self.assertIn("Riga, LV", report)
        self.assertIn("°F", report)


if __name__ == "__main__":
    unittest.main()
