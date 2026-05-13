# 🌤 Weather Tracker Dashboard

A Python application for real-time weather monitoring with history storage, trend analysis, and a GUI dashboard.

---

## 📦 Features

| Feature | CLI | GUI |
|---|---|---|
| Live weather (temp, humidity, wind, pressure) | ✅ | ✅ |
| 5-day forecast | ✅ | ✅ |
| Weather alerts (storm, heat, freeze, wind) | ✅ | ✅ |
| History storage (JSON + CSV) | ✅ | ✅ |
| Filter history by city / date range | ✅ | ✅ |
| Statistical analysis (min/max/avg) | ✅ | ✅ |
| Temperature trend graphs (matplotlib) | ✅ | ✅ |
| Multi-city tracker | ✅ | ✅ |
| Auto-refresh | — | ✅ |
| Export CSV | ✅ | ✅ |

---

## 🚀 Setup

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Get a Free API Key

1. Sign up at [OpenWeatherMap](https://openweathermap.org/api)
2. Go to **API Keys** in your account
3. Copy your key (free tier gives 60 calls/min)

### 3. Set Your API Key

```bash
# Method A: CLI argument
python main.py --api-key YOUR_API_KEY_HERE

# Method B: Environment variable
export OPENWEATHER_API_KEY=YOUR_API_KEY_HERE   # Linux/Mac
set OPENWEATHER_API_KEY=YOUR_API_KEY_HERE      # Windows
```

---

## 🖥 Usage

### Interactive CLI Menu
```bash
python main.py
```

### GUI Dashboard
```bash
python main.py --gui
```

### Quick Lookup
```bash
python main.py --city London
python main.py --city "New York"
python main.py --city Lahore
```

---

## 📁 Project Structure

```
weather_tracker/
├── main.py                  # Entry point (CLI/GUI launcher)
├── requirements.txt         # Python dependencies
├── config.json              # Auto-generated config (API key, settings)
├── modules/
│   ├── __init__.py
│   ├── api.py               # OpenWeatherMap API integration
│   ├── storage.py           # JSON/CSV history storage & analysis
│   ├── cli.py               # CLI interface & display
│   ├── gui.py               # Tkinter GUI dashboard
│   └── config.py            # Configuration management
└── data/
    ├── weather_history.json # Weather history (JSON)
    └── weather_history.csv  # Weather history (CSV)
```

---

## 📋 CLI Menu Reference

```
MAIN MENU
─────────────────────────────────────────────────────
[1] 🌤  Get Current Weather       → Fetch & save weather for any city
[2] 📅  View 5-Day Forecast       → 3-hour interval forecast
[3] 📜  View History              → Browse saved records with filters
[4] 📊  Analyze Data / Statistics → Min/max/avg + optional graphs
[5] 💾  Save / Export Data        → Export CSV, manage files
[6] 🏙️   Multi-City Tracker        → Track and compare multiple cities
[7] ⚙️   Settings                  → API key, units, preferences
[8] 🚪  Exit
```

---

## ⚙️ Configuration (`config.json`)

Auto-created on first run. You can edit it manually:

```json
{
  "api_key": "your_key_here",
  "units": "metric",
  "auto_refresh_interval": 300,
  "max_history_records": 1000,
  "alert_thresholds": {
    "high_temp": 40,
    "low_temp": 0,
    "high_wind": 50,
    "high_humidity": 90
  }
}
```

Set `"units"` to `"imperial"` for Fahrenheit / mph.

---

## 🌡 Weather Alerts

Automatic alerts are triggered for:

- 🔥 **Heat**: Temperature ≥ 40°C
- 🥶 **Freeze**: Temperature ≤ 0°C
- 💨 **Wind**: Wind speed ≥ 50 m/s
- 💧 **Humidity**: Humidity ≥ 90%
- ⛈ Thunderstorm / 🌪 Tornado / 🌀 Hurricane conditions

---

## 📊 Data Storage

All weather records are saved automatically in two formats:

- **`data/weather_history.json`** — Full record with all fields
- **`data/weather_history.csv`** — Tabular format for spreadsheets

---

## 🛠 Error Handling

| Error | Message |
|---|---|
| Invalid API key | "Invalid API key. Please check your key." |
| City not found | "City not found. Please check the city name." |
| No internet | "No internet connection. Please check your network." |
| Rate limit hit | "API rate limit exceeded. Please wait before retrying." |
| Timeout | "Request timed out. Please try again." |

---

## 📈 Graph Requirements

Temperature trend graphs require matplotlib:

```bash
pip install matplotlib
```

---

## 🔑 API Key Notes

- Free tier: 60 calls/minute, 1,000,000 calls/month
- No credit card required for free tier
- Key activates within ~2 hours of creation

---

## 📝 License

MIT License — Free to use and modify.

## Developed By

Muhammad Junaid 

# Real-Time-Currency-Converter-using-API
