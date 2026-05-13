"""
Weather data storage module.
Supports JSON and CSV formats with filtering and analysis.
"""

import json
import csv
import os
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional
from .config import Config


class WeatherStorage:
    """Manages weather history storage in JSON and CSV formats."""

    def __init__(self):
        self.config = Config.load()
        self.data_dir = Config.DATA_DIR
        self.data_dir.mkdir(exist_ok=True)
        self.json_file = self.data_dir / "weather_history.json"
        self.csv_file = self.data_dir / "weather_history.csv"

        self.CSV_FIELDS = [
            "timestamp", "city", "country", "temperature", "feels_like",
            "temp_min", "temp_max", "humidity", "pressure", "condition",
            "description", "wind_speed", "wind_direction", "visibility",
            "cloudiness"
        ]

    def save(self, weather: dict) -> bool:
        """Save weather record to both JSON and CSV."""
        try:
            self._save_json(weather)
            self._save_csv(weather)
            return True
        except Exception as e:
            print(f"❌ Error saving data: {e}")
            return False

    def _save_json(self, weather: dict):
        """Append weather record to JSON file."""
        records = self._load_json_raw()
        records.append(weather)

        # Trim to max records
        max_records = self.config["max_history_records"]
        if len(records) > max_records:
            records = records[-max_records:]

        with open(self.json_file, "w") as f:
            json.dump(records, f, indent=2)

    def _save_csv(self, weather: dict):
        """Append weather record to CSV file."""
        file_exists = self.csv_file.exists()
        with open(self.csv_file, "a", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=self.CSV_FIELDS, extrasaction="ignore")
            if not file_exists:
                writer.writeheader()
            writer.writerow(weather)

    def _load_json_raw(self) -> list:
        """Load raw JSON records."""
        if not self.json_file.exists():
            return []
        try:
            with open(self.json_file, "r") as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError):
            return []

    def get_history(
        self,
        city: Optional[str] = None,
        days: Optional[int] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        limit: Optional[int] = None
    ) -> list:
        """Get filtered weather history records."""
        records = self._load_json_raw()

        # Filter by city (case-insensitive)
        if city:
            records = [r for r in records if r.get("city", "").lower() == city.lower()]

        # Filter by date range
        if days:
            cutoff = datetime.now() - timedelta(days=days)
            records = [
                r for r in records
                if self._parse_dt(r.get("timestamp", "")) >= cutoff
            ]
        elif start_date or end_date:
            if start_date:
                start_dt = datetime.fromisoformat(start_date)
                records = [r for r in records if self._parse_dt(r.get("timestamp", "")) >= start_dt]
            if end_date:
                end_dt = datetime.fromisoformat(end_date)
                records = [r for r in records if self._parse_dt(r.get("timestamp", "")) <= end_dt]

        # Sort by timestamp descending
        records.sort(key=lambda r: r.get("timestamp", ""), reverse=True)

        if limit:
            records = records[:limit]

        return records

    def get_cities(self) -> list:
        """Get list of unique tracked cities."""
        records = self._load_json_raw()
        cities = list(set(r.get("city", "") for r in records if r.get("city")))
        return sorted(cities)

    def get_statistics(self, city: Optional[str] = None, days: int = 7) -> dict:
        """Compute statistical summary for a city or all cities."""
        records = self.get_history(city=city, days=days)

        if not records:
            return {}

        temps = [r["temperature"] for r in records if "temperature" in r]
        humidities = [r["humidity"] for r in records if "humidity" in r]
        wind_speeds = [r["wind_speed"] for r in records if "wind_speed" in r]

        conditions = {}
        for r in records:
            cond = r.get("condition", "Unknown")
            conditions[cond] = conditions.get(cond, 0) + 1

        return {
            "record_count": len(records),
            "period_days": days,
            "city": city or "All Cities",
            "temperature": {
                "min": round(min(temps), 1) if temps else None,
                "max": round(max(temps), 1) if temps else None,
                "avg": round(sum(temps) / len(temps), 1) if temps else None,
            },
            "humidity": {
                "min": round(min(humidities), 1) if humidities else None,
                "max": round(max(humidities), 1) if humidities else None,
                "avg": round(sum(humidities) / len(humidities), 1) if humidities else None,
            },
            "wind_speed": {
                "min": round(min(wind_speeds), 1) if wind_speeds else None,
                "max": round(max(wind_speeds), 1) if wind_speeds else None,
                "avg": round(sum(wind_speeds) / len(wind_speeds), 1) if wind_speeds else None,
            },
            "most_common_condition": max(conditions, key=conditions.get) if conditions else None,
            "conditions_breakdown": conditions
        }

    def export_csv(self, output_path: str, city: Optional[str] = None) -> bool:
        """Export filtered history to a CSV file."""
        records = self.get_history(city=city)
        if not records:
            return False
        try:
            with open(output_path, "w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=self.CSV_FIELDS, extrasaction="ignore")
                writer.writeheader()
                writer.writerows(records)
            return True
        except IOError:
            return False

    def delete_city_history(self, city: str) -> int:
        """Delete all records for a city. Returns count deleted."""
        records = self._load_json_raw()
        original_count = len(records)
        records = [r for r in records if r.get("city", "").lower() != city.lower()]
        deleted = original_count - len(records)
        with open(self.json_file, "w") as f:
            json.dump(records, f, indent=2)
        return deleted

    def clear_all(self) -> bool:
        """Clear all history records."""
        try:
            with open(self.json_file, "w") as f:
                json.dump([], f)
            if self.csv_file.exists():
                self.csv_file.unlink()
            return True
        except Exception:
            return False

    @staticmethod
    def _parse_dt(timestamp: str) -> datetime:
        """Safely parse datetime from ISO format string."""
        try:
            return datetime.fromisoformat(timestamp)
        except (ValueError, TypeError):
            return datetime.min
