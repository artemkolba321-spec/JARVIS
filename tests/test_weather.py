import unittest
from unittest.mock import Mock, patch

from weather import clothing_advice, format_weather_report, get_current_weather


class WeatherTests(unittest.TestCase):
    @patch("weather.requests.get")
    def test_fetch_uses_configured_city_and_fahrenheit(self, get):
        response = Mock()
        response.status_code = 200
        response.json.return_value = {
            "name": "Riga", "sys": {"country": "LV"},
            "main": {"temp": 34, "feels_like": 28, "humidity": 70},
            "weather": [{"description": "light rain"}], "wind": {"speed": 8},
        }
        get.return_value = response
        result = get_current_weather("Riga", "test-secret", "imperial")
        self.assertEqual(result["temperature_unit"], "°F")
        self.assertEqual(result["temperature"], 34)
        self.assertEqual(get.call_args.kwargs["params"]["q"], "Riga")
        self.assertEqual(get.call_args.kwargs["params"]["units"], "imperial")
        self.assertNotIn("test-secret", repr(get.call_args))

    def test_clothing_advice_mentions_rain_and_cold(self):
        advice = clothing_advice({
            "feels_like": 28, "units": "imperial",
            "description": "light rain", "wind_speed": 8,
        })
        self.assertIn("тёплую куртку", advice)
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
