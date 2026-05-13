"""
Configuration management for Weather Tracker.
"""

import os
import json
from pathlib import Path


class Config:
    BASE_DIR = Path(__file__).parent.parent
    CONFIG_FILE = BASE_DIR / "config.json"
    DATA_DIR = BASE_DIR / "data"

    DEFAULT_CONFIG = {
        "api_key": "f3d8d37a4dc8438bfc3e50e99786aee7",
        "base_url": "https://api.openweathermap.org/data/2.5",
        "units": "metric",
        "auto_refresh_interval": 300,  # seconds
        "max_history_records": 1000,
        "alert_thresholds": {
            "high_temp": 40,
            "low_temp": 0,
            "high_wind": 50,
            "high_humidity": 90
        }
    }

    @classmethod
    def load(cls) -> dict:
        """Load configuration from file."""
        cls.DATA_DIR.mkdir(exist_ok=True)
        if cls.CONFIG_FILE.exists():
            with open(cls.CONFIG_FILE, "r") as f:
                config = json.load(f)
            # Merge with defaults to ensure all keys exist
            merged = cls.DEFAULT_CONFIG.copy()
            merged.update(config)
            return merged
        return cls.DEFAULT_CONFIG.copy()

    @classmethod
    def save(cls, config: dict):
        """Save configuration to file."""
        with open(cls.CONFIG_FILE, "w") as f:
            json.dump(config, f, indent=2)

    @classmethod
    def save_api_key(cls, api_key: str):
        """Save API key to config."""
        config = cls.load()
        config["api_key"] = api_key
        cls.save(config)

    @classmethod
    def get_api_key(cls) -> str:
        """Get API key from config or environment."""
        env_key = os.getenv("OPENWEATHER_API_KEY", "")
        if env_key:
            return env_key
        config = cls.load()
        return config.get("api_key", "")
