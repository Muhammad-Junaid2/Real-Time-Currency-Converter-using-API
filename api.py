"""
OpenWeatherMap API integration module.
Handles all weather data fetching with error handling.
"""

import requests
import time
from datetime import datetime
from typing import Optional
from .config import Config


class WeatherAPIError(Exception):
    """Custom exception for weather API errors."""
    pass


class WeatherAPI:
    """Handles all interactions with OpenWeatherMap API."""

    def __init__(self):
        self.config = Config.load()
        self.api_key = Config.get_api_key()
        self.base_url = self.config["base_url"]
        self.units = self.config["units"]
        self.session = requests.Session()
        self.session.timeout = 10

    def _make_request(self, endpoint: str, params: dict) -> dict:
        """Make an API request with error handling."""
        if not self.api_key:
            raise WeatherAPIError(
                "No API key configured. Run: python main.py --api-key YOUR_KEY"
            )

        params["appid"] = self.api_key
        params["units"] = self.units

        try:
            url = f"{self.base_url}/{endpoint}"
            response = self.session.get(url, params=params)

            if response.status_code == 401:
                raise WeatherAPIError("Invalid API key. Please check your key.")
            elif response.status_code == 404:
                raise WeatherAPIError("City not found. Please check the city name.")
            elif response.status_code == 429:
                raise WeatherAPIError("API rate limit exceeded. Please wait before retrying.")
            elif response.status_code != 200:
                raise WeatherAPIError(f"API error {response.status_code}: {response.text}")

            return response.json()

        except requests.exceptions.ConnectionError:
            raise WeatherAPIError("No internet connection. Please check your network.")
        except requests.exceptions.Timeout:
            raise WeatherAPIError("Request timed out. Please try again.")
        except requests.exceptions.RequestException as e:
            raise WeatherAPIError(f"Network error: {str(e)}")

    def get_current_weather(self, city: str) -> dict:
        """Fetch current weather for a city."""
        data = self._make_request("weather", {"q": city.strip()})
        return self._parse_current_weather(data)

    def get_forecast(self, city: str) -> list:
        """Fetch 5-day/3-hour forecast for a city."""
        data = self._make_request("forecast", {"q": city.strip(), "cnt": 40})
        return self._parse_forecast(data)

    def _parse_current_weather(self, data: dict) -> dict:
        """Parse raw API response into clean weather record."""
        return {
            "city": data["name"],
            "country": data["sys"]["country"],
            "temperature": round(data["main"]["temp"], 1),
            "feels_like": round(data["main"]["feels_like"], 1),
            "temp_min": round(data["main"]["temp_min"], 1),
            "temp_max": round(data["main"]["temp_max"], 1),
            "humidity": data["main"]["humidity"],
            "pressure": data["main"]["pressure"],
            "condition": data["weather"][0]["main"],
            "description": data["weather"][0]["description"].capitalize(),
            "wind_speed": round(data["wind"].get("speed", 0), 1),
            "wind_direction": data["wind"].get("deg", 0),
            "visibility": data.get("visibility", 0) // 1000,
            "cloudiness": data["clouds"]["all"],
            "sunrise": datetime.fromtimestamp(data["sys"]["sunrise"]).strftime("%H:%M"),
            "sunset": datetime.fromtimestamp(data["sys"]["sunset"]).strftime("%H:%M"),
            "timestamp": datetime.now().isoformat(),
            "unix_time": int(time.time()),
            "icon": data["weather"][0]["icon"],
            "coord": {
                "lat": data["coord"]["lat"],
                "lon": data["coord"]["lon"]
            }
        }

    def _parse_forecast(self, data: dict) -> list:
        """Parse 5-day forecast data."""
        forecasts = []
        for item in data["list"]:
            forecasts.append({
                "datetime": item["dt_txt"],
                "temperature": round(item["main"]["temp"], 1),
                "humidity": item["main"]["humidity"],
                "condition": item["weather"][0]["main"],
                "description": item["weather"][0]["description"].capitalize(),
                "wind_speed": round(item["wind"]["speed"], 1),
                "cloudiness": item["clouds"]["all"]
            })
        return forecasts

    def check_alerts(self, weather: dict) -> list:
        """Generate weather alerts based on conditions."""
        alerts = []
        thresholds = self.config["alert_thresholds"]

        if weather["temperature"] >= thresholds["high_temp"]:
            alerts.append(f"🔥 HEAT ALERT: Temperature {weather['temperature']}°C is extreme!")
        if weather["temperature"] <= thresholds["low_temp"]:
            alerts.append(f"🥶 FREEZE ALERT: Temperature {weather['temperature']}°C is freezing!")
        if weather["wind_speed"] >= thresholds["high_wind"]:
            alerts.append(f"💨 WIND ALERT: Wind speed {weather['wind_speed']} km/h is dangerous!")
        if weather["humidity"] >= thresholds["high_humidity"]:
            alerts.append(f"💧 HUMIDITY ALERT: Humidity {weather['humidity']}% is very high!")

        condition = weather["condition"].lower()
        if "thunderstorm" in condition:
            alerts.append("⛈ STORM ALERT: Thunderstorm conditions detected!")
        elif "tornado" in condition:
            alerts.append("🌪 TORNADO ALERT: Seek shelter immediately!")
        elif "hurricane" in condition or "typhoon" in condition:
            alerts.append("🌀 HURRICANE ALERT: Extremely dangerous conditions!")

        return alerts
