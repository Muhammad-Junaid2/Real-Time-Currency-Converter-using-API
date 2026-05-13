"""
CLI interface for Weather Tracker.
Provides a rich terminal menu and display system.
"""

import os
import sys
from datetime import datetime
from typing import Optional
from .api import WeatherAPI, WeatherAPIError
from .storage import WeatherStorage
from .config import Config


# ANSI Colors
class Colors:
    RESET = "\033[0m"
    BOLD = "\033[1m"
    DIM = "\033[2m"

    # Foreground
    RED = "\033[31m"
    GREEN = "\033[32m"
    YELLOW = "\033[33m"
    BLUE = "\033[34m"
    MAGENTA = "\033[35m"
    CYAN = "\033[36m"
    WHITE = "\033[37m"
    BRIGHT_RED = "\033[91m"
    BRIGHT_GREEN = "\033[92m"
    BRIGHT_YELLOW = "\033[93m"
    BRIGHT_BLUE = "\033[94m"
    BRIGHT_MAGENTA = "\033[95m"
    BRIGHT_CYAN = "\033[96m"

    # Background
    BG_BLUE = "\033[44m"
    BG_CYAN = "\033[46m"


C = Colors


def clear():
    os.system("cls" if os.name == "nt" else "clear")


def hr(char="─", width=60, color=C.CYAN):
    print(f"{color}{char * width}{C.RESET}")


def header():
    clear()
    print(f"\n{C.BRIGHT_CYAN}{C.BOLD}")
    print("  ╔══════════════════════════════════════════════════════╗")
    print("  ║         🌤  WEATHER TRACKER DASHBOARD  🌤            ║")
    print("  ║           Real-time Weather Monitoring               ║")
    print("  ╚══════════════════════════════════════════════════════╝")
    print(f"{C.RESET}")


def get_condition_icon(condition: str) -> str:
    icons = {
        "Clear": "☀️ ", "Clouds": "☁️ ", "Rain": "🌧️ ",
        "Drizzle": "🌦️ ", "Thunderstorm": "⛈️ ", "Snow": "❄️ ",
        "Mist": "🌫️ ", "Fog": "🌫️ ", "Haze": "🌫️ ",
        "Dust": "💨 ", "Smoke": "🌫️ ", "Tornado": "🌪️ "
    }
    return icons.get(condition, "🌡️ ")


def get_wind_direction(degrees: int) -> str:
    dirs = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]
    idx = round(degrees / 45) % 8
    return dirs[idx]


def display_weather(weather: dict, show_alerts: bool = True):
    """Pretty-print a weather record."""
    icon = get_condition_icon(weather["condition"])
    city_line = f"{weather['city']}, {weather['country']}"
    ts = datetime.fromisoformat(weather["timestamp"]).strftime("%Y-%m-%d %H:%M:%S")

    hr("═", 60, C.BRIGHT_CYAN)
    print(f"  {icon} {C.BRIGHT_YELLOW}{C.BOLD}{city_line}{C.RESET}  {C.DIM}{ts}{C.RESET}")
    hr("─", 60)

    # Temperature block
    temp_color = C.BRIGHT_RED if weather["temperature"] > 30 else (
        C.BRIGHT_CYAN if weather["temperature"] < 10 else C.BRIGHT_YELLOW)
    print(f"  {temp_color}{C.BOLD}🌡  Temperature:{C.RESET} {temp_color}{weather['temperature']}°C{C.RESET}  "
          f"(Feels like {weather['feels_like']}°C)")
    print(f"  {C.DIM}   Min: {weather['temp_min']}°C  │  Max: {weather['temp_max']}°C{C.RESET}")

    print(f"\n  {C.BRIGHT_BLUE}💧 Humidity:    {C.RESET}{weather['humidity']}%")
    print(f"  {C.CYAN}🌬  Wind:        {C.RESET}{weather['wind_speed']} m/s "
          f"({get_wind_direction(weather['wind_direction'])})")
    print(f"  {C.MAGENTA}🔽 Pressure:    {C.RESET}{weather['pressure']} hPa")
    print(f"  {C.WHITE}👁  Visibility:  {C.RESET}{weather['visibility']} km")
    print(f"  {C.DIM}☁  Cloudiness:  {weather['cloudiness']}%{C.RESET}")
    print(f"  {C.BRIGHT_YELLOW}🌅 Sunrise:     {C.RESET}{weather['sunrise']}  "
          f"{C.BRIGHT_YELLOW}🌇 Sunset:{C.RESET} {weather['sunset']}")
    print(f"\n  {C.BRIGHT_GREEN}Condition:     {C.RESET}{icon}{weather['description']}")

    if show_alerts:
        api = WeatherAPI()
        alerts = api.check_alerts(weather)
        if alerts:
            print()
            hr("!", 60, C.BRIGHT_RED)
            print(f"  {C.BRIGHT_RED}{C.BOLD}⚠ WEATHER ALERTS{C.RESET}")
            for alert in alerts:
                print(f"  {C.BRIGHT_RED}{alert}{C.RESET}")
            hr("!", 60, C.BRIGHT_RED)

    hr("═", 60, C.BRIGHT_CYAN)


def display_forecast(forecasts: list):
    """Display 5-day forecast summary."""
    hr("═", 60, C.BRIGHT_BLUE)
    print(f"  {C.BRIGHT_BLUE}{C.BOLD}📅 5-DAY FORECAST (3-hour intervals){C.RESET}")
    hr("─", 60)

    current_date = None
    for item in forecasts[:16]:  # Show first 48 hours in detail
        dt = datetime.strptime(item["datetime"], "%Y-%m-%d %H:%M:%S")
        date_str = dt.strftime("%a %b %d")
        time_str = dt.strftime("%H:%M")
        icon = get_condition_icon(item["condition"])

        if date_str != current_date:
            if current_date:
                print()
            print(f"  {C.BRIGHT_YELLOW}{C.BOLD}{date_str}{C.RESET}")
            current_date = date_str

        temp_c = C.BRIGHT_RED if item["temperature"] > 30 else (
            C.BRIGHT_CYAN if item["temperature"] < 10 else C.BRIGHT_GREEN)
        print(f"    {C.DIM}{time_str}{C.RESET}  {icon} {temp_c}{item['temperature']:>5.1f}°C{C.RESET}  "
              f"💧{item['humidity']:>3}%  💨{item['wind_speed']:>4.1f}m/s  "
              f"{C.DIM}{item['description'][:20]}{C.RESET}")
    hr("═", 60, C.BRIGHT_BLUE)


def display_history_table(records: list, limit: int = 20):
    """Display history records in a formatted table."""
    if not records:
        print(f"  {C.YELLOW}No history records found.{C.RESET}")
        return

    hr("═", 70, C.BRIGHT_MAGENTA)
    print(f"  {C.BRIGHT_MAGENTA}{C.BOLD}📜 WEATHER HISTORY ({len(records)} records){C.RESET}")
    hr("─", 70)
    print(f"  {C.BOLD}{'Timestamp':<20} {'City':<15} {'Temp':>6} {'Humidity':>8} "
          f"{'Wind':>7} {'Condition':<15}{C.RESET}")
    hr("─", 70)

    for rec in records[:limit]:
        ts = rec.get("timestamp", "")[:16]
        city = rec.get("city", "")[:14]
        temp = f"{rec.get('temperature', '?')}°C"
        hum = f"{rec.get('humidity', '?')}%"
        wind = f"{rec.get('wind_speed', '?')}m/s"
        cond = rec.get("condition", "")[:14]

        print(f"  {C.DIM}{ts:<20}{C.RESET} {C.BRIGHT_CYAN}{city:<15}{C.RESET} "
              f"{C.BRIGHT_YELLOW}{temp:>6}{C.RESET} {C.BLUE}{hum:>8}{C.RESET} "
              f"{C.CYAN}{wind:>7}{C.RESET} {cond:<15}")

    if len(records) > limit:
        print(f"\n  {C.DIM}... and {len(records) - limit} more records.{C.RESET}")
    hr("═", 70, C.BRIGHT_MAGENTA)


def display_statistics(stats: dict):
    """Display statistics summary."""
    if not stats:
        print(f"  {C.YELLOW}No statistics available.{C.RESET}")
        return

    hr("═", 60, C.BRIGHT_GREEN)
    print(f"  {C.BRIGHT_GREEN}{C.BOLD}📊 WEATHER STATISTICS — {stats['city']}{C.RESET}")
    print(f"  {C.DIM}Period: Last {stats['period_days']} days  │  "
          f"Records: {stats['record_count']}{C.RESET}")
    hr("─", 60)

    t = stats["temperature"]
    h = stats["humidity"]
    w = stats["wind_speed"]

    print(f"\n  {C.BRIGHT_YELLOW}🌡  Temperature:{C.RESET}")
    print(f"     Min: {t['min']}°C  │  Max: {t['max']}°C  │  Avg: {t['avg']}°C")
    print(f"\n  {C.BRIGHT_BLUE}💧 Humidity:{C.RESET}")
    print(f"     Min: {h['min']}%   │  Max: {h['max']}%   │  Avg: {h['avg']}%")
    print(f"\n  {C.CYAN}🌬  Wind Speed:{C.RESET}")
    print(f"     Min: {w['min']} m/s │  Max: {w['max']} m/s │  Avg: {w['avg']} m/s")
    print(f"\n  {C.BRIGHT_GREEN}Most Common:{C.RESET} "
          f"{get_condition_icon(stats['most_common_condition'])} {stats['most_common_condition']}")

    print(f"\n  {C.BOLD}Conditions Breakdown:{C.RESET}")
    for cond, count in sorted(stats["conditions_breakdown"].items(),
                               key=lambda x: x[1], reverse=True):
        bar = "█" * min(count, 30)
        print(f"    {get_condition_icon(cond)} {cond:<15} {C.BRIGHT_GREEN}{bar}{C.RESET} {count}")

    hr("═", 60, C.BRIGHT_GREEN)


class WeatherCLI:
    """Main CLI interface controller."""

    def __init__(self):
        self.api = WeatherAPI()
        self.storage = WeatherStorage()
        self.tracked_cities = []

    def quick_lookup(self, city: str):
        """Quick weather lookup from command line arg."""
        print(f"\n{C.BRIGHT_CYAN}Fetching weather for {city}...{C.RESET}")
        try:
            weather = self.api.get_current_weather(city)
            display_weather(weather)
            self.storage.save(weather)
        except WeatherAPIError as e:
            print(f"\n{C.BRIGHT_RED}❌ {e}{C.RESET}\n")

    def run(self):
        """Run the main interactive CLI menu."""
        while True:
            header()
            config = Config.load()
            api_status = (f"{C.BRIGHT_GREEN}✓ Connected{C.RESET}"
                         if config["api_key"] else f"{C.BRIGHT_RED}✗ No API key{C.RESET}")
            cities = self.storage.get_cities()
            print(f"  API Status: {api_status}  │  "
                  f"Tracked Cities: {C.BRIGHT_CYAN}{len(cities)}{C.RESET}  │  "
                  f"Records: {C.BRIGHT_CYAN}{len(self.storage.get_history())}{C.RESET}")
            print()
            print(f"  {C.BOLD}MAIN MENU{C.RESET}")
            hr("─")
            options = [
                ("1", "🌤  Get Current Weather"),
                ("2", "📅  View 5-Day Forecast"),
                ("3", "📜  View History"),
                ("4", "📊  Analyze Data / Statistics"),
                ("5", "💾  Save / Export Data"),
                ("6", "🏙️   Multi-City Tracker"),
                ("7", "⚙️   Settings"),
                ("8", "🚪  Exit"),
            ]
            for key, label in options:
                print(f"  {C.BRIGHT_CYAN}[{key}]{C.RESET} {label}")
            hr("─")
            choice = input(f"\n  {C.BOLD}Enter choice: {C.RESET}").strip()

            if choice == "1":
                self.menu_get_weather()
            elif choice == "2":
                self.menu_forecast()
            elif choice == "3":
                self.menu_history()
            elif choice == "4":
                self.menu_analyze()
            elif choice == "5":
                self.menu_save_export()
            elif choice == "6":
                self.menu_multi_city()
            elif choice == "7":
                self.menu_settings()
            elif choice == "8":
                print(f"\n  {C.BRIGHT_CYAN}👋 Goodbye!{C.RESET}\n")
                sys.exit(0)

    def menu_get_weather(self):
        header()
        print(f"  {C.BRIGHT_YELLOW}{C.BOLD}🌤  GET CURRENT WEATHER{C.RESET}\n")

        cities = self.storage.get_cities()
        if cities:
            print(f"  {C.DIM}Recently tracked: {', '.join(cities[:5])}{C.RESET}")

        city = input(f"\n  Enter city name: ").strip()
        if not city:
            return

        print(f"\n  {C.DIM}Fetching weather for {city.title()}...{C.RESET}")
        try:
            weather = self.api.get_current_weather(city)
            display_weather(weather)
            saved = self.storage.save(weather)
            if saved:
                print(f"  {C.BRIGHT_GREEN}✅ Data saved to history.{C.RESET}")
        except WeatherAPIError as e:
            print(f"\n  {C.BRIGHT_RED}❌ {e}{C.RESET}")

        input(f"\n  {C.DIM}Press Enter to continue...{C.RESET}")

    def menu_forecast(self):
        header()
        print(f"  {C.BRIGHT_BLUE}{C.BOLD}📅  5-DAY FORECAST{C.RESET}\n")

        city = input(f"  Enter city name: ").strip()
        if not city:
            return

        print(f"\n  {C.DIM}Fetching forecast for {city.title()}...{C.RESET}")
        try:
            forecasts = self.api.get_forecast(city)
            display_forecast(forecasts)
        except WeatherAPIError as e:
            print(f"\n  {C.BRIGHT_RED}❌ {e}{C.RESET}")

        input(f"\n  {C.DIM}Press Enter to continue...{C.RESET}")

    def menu_history(self):
        header()
        print(f"  {C.BRIGHT_MAGENTA}{C.BOLD}📜  WEATHER HISTORY{C.RESET}\n")

        cities = self.storage.get_cities()
        if cities:
            print(f"  Available cities: {C.BRIGHT_CYAN}{', '.join(cities)}{C.RESET}")

        print(f"\n  {C.BOLD}Filter Options:{C.RESET}")
        city = input(f"  City (Enter for all): ").strip() or None
        days_input = input(f"  Days back (Enter for all): ").strip()
        days = int(days_input) if days_input.isdigit() else None

        records = self.storage.get_history(city=city, days=days)
        display_history_table(records)
        input(f"\n  {C.DIM}Press Enter to continue...{C.RESET}")

    def menu_analyze(self):
        header()
        print(f"  {C.BRIGHT_GREEN}{C.BOLD}📊  DATA ANALYSIS{C.RESET}\n")

        cities = self.storage.get_cities()
        if not cities:
            print(f"  {C.YELLOW}No history data available. Fetch some weather first!{C.RESET}")
            input(f"\n  {C.DIM}Press Enter to continue...{C.RESET}")
            return

        print(f"  Available cities: {C.BRIGHT_CYAN}{', '.join(cities)}{C.RESET}")
        city = input(f"\n  City to analyze (Enter for all): ").strip() or None
        days_input = input(f"  Days to analyze (default 7): ").strip()
        days = int(days_input) if days_input.isdigit() else 7

        stats = self.storage.get_statistics(city=city, days=days)
        display_statistics(stats)

        # Try matplotlib graphs
        show_graph = input(f"\n  Show temperature trend graph? (y/n): ").strip().lower()
        if show_graph == "y":
            self._show_graph(city, days)

        input(f"\n  {C.DIM}Press Enter to continue...{C.RESET}")

    def _show_graph(self, city: Optional[str], days: int):
        try:
            import matplotlib.pyplot as plt
            import matplotlib.dates as mdates
            from datetime import datetime

            records = self.storage.get_history(city=city, days=days)
            if not records:
                print(f"  {C.YELLOW}No data to graph.{C.RESET}")
                return

            records = sorted(records, key=lambda r: r.get("timestamp", ""))
            dates = [datetime.fromisoformat(r["timestamp"]) for r in records]
            temps = [r["temperature"] for r in records]
            humidities = [r["humidity"] for r in records]

            fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 7))
            fig.patch.set_facecolor("#0d1117")

            title = f"Weather Trends — {city or 'All Cities'} (Last {days} days)"
            fig.suptitle(title, color="white", fontsize=14, fontweight="bold")

            # Temperature
            ax1.set_facecolor("#161b22")
            ax1.plot(dates, temps, color="#f7c948", linewidth=2, marker="o", markersize=4)
            ax1.fill_between(dates, temps, alpha=0.15, color="#f7c948")
            ax1.set_ylabel("Temperature (°C)", color="white")
            ax1.tick_params(colors="white")
            ax1.spines["bottom"].set_color("#30363d")
            ax1.spines["left"].set_color("#30363d")
            ax1.spines["top"].set_visible(False)
            ax1.spines["right"].set_visible(False)
            ax1.grid(True, alpha=0.2, color="#30363d")
            ax1.xaxis.set_major_formatter(mdates.DateFormatter("%m-%d %H:%M"))

            # Humidity
            ax2.set_facecolor("#161b22")
            ax2.plot(dates, humidities, color="#58a6ff", linewidth=2, marker="s", markersize=4)
            ax2.fill_between(dates, humidities, alpha=0.15, color="#58a6ff")
            ax2.set_ylabel("Humidity (%)", color="white")
            ax2.tick_params(colors="white")
            ax2.spines["bottom"].set_color("#30363d")
            ax2.spines["left"].set_color("#30363d")
            ax2.spines["top"].set_visible(False)
            ax2.spines["right"].set_visible(False)
            ax2.grid(True, alpha=0.2, color="#30363d")
            ax2.xaxis.set_major_formatter(mdates.DateFormatter("%m-%d %H:%M"))

            plt.xticks(rotation=30)
            plt.tight_layout()
            plt.show()

        except ImportError:
            print(f"  {C.YELLOW}matplotlib not installed. Run: pip install matplotlib{C.RESET}")
        except Exception as e:
            print(f"  {C.RED}Graph error: {e}{C.RESET}")

    def menu_save_export(self):
        header()
        print(f"  {C.BRIGHT_CYAN}{C.BOLD}💾  SAVE / EXPORT DATA{C.RESET}\n")

        print(f"  Data files location: {C.BRIGHT_CYAN}{Config.DATA_DIR}{C.RESET}")
        print(f"  JSON: weather_history.json")
        print(f"  CSV:  weather_history.csv\n")

        print(f"  {C.BOLD}Options:{C.RESET}")
        print(f"  {C.CYAN}[1]{C.RESET} Export city data to CSV")
        print(f"  {C.CYAN}[2]{C.RESET} View data file paths")
        print(f"  {C.CYAN}[3]{C.RESET} Clear city history")
        print(f"  {C.CYAN}[4]{C.RESET} Clear ALL history")
        print(f"  {C.CYAN}[b]{C.RESET} Back")

        choice = input(f"\n  Choice: ").strip()
        if choice == "1":
            cities = self.storage.get_cities()
            print(f"  Cities: {', '.join(cities) or 'none'}")
            city = input(f"  City to export (Enter for all): ").strip() or None
            output = input(f"  Output filename (default: export.csv): ").strip() or "export.csv"
            success = self.storage.export_csv(output, city=city)
            if success:
                print(f"  {C.BRIGHT_GREEN}✅ Exported to {output}{C.RESET}")
            else:
                print(f"  {C.YELLOW}No data to export.{C.RESET}")
        elif choice == "2":
            print(f"\n  JSON: {Config.DATA_DIR / 'weather_history.json'}")
            print(f"  CSV:  {Config.DATA_DIR / 'weather_history.csv'}")
        elif choice == "3":
            city = input(f"  City name to delete: ").strip()
            count = self.storage.delete_city_history(city)
            print(f"  {C.BRIGHT_GREEN}✅ Deleted {count} records for {city}.{C.RESET}")
        elif choice == "4":
            confirm = input(f"  {C.BRIGHT_RED}Delete ALL history? (yes/no): {C.RESET}").strip()
            if confirm == "yes":
                self.storage.clear_all()
                print(f"  {C.BRIGHT_GREEN}✅ All history cleared.{C.RESET}")

        input(f"\n  {C.DIM}Press Enter to continue...{C.RESET}")

    def menu_multi_city(self):
        """Multi-city weather tracking."""
        while True:
            header()
            print(f"  {C.BRIGHT_CYAN}{C.BOLD}🏙️  MULTI-CITY TRACKER{C.RESET}\n")

            cities = self.storage.get_cities()
            if self.tracked_cities:
                print(f"  Session cities: {C.BRIGHT_CYAN}{', '.join(self.tracked_cities)}{C.RESET}")
            print(f"  History cities: {C.DIM}{', '.join(cities) or 'none'}{C.RESET}\n")

            print(f"  {C.CYAN}[1]{C.RESET} Add city to session")
            print(f"  {C.CYAN}[2]{C.RESET} Fetch all session cities")
            print(f"  {C.CYAN}[3]{C.RESET} Compare city temperatures")
            print(f"  {C.CYAN}[4]{C.RESET} Clear session cities")
            print(f"  {C.CYAN}[b]{C.RESET} Back")

            choice = input(f"\n  Choice: ").strip()
            if choice == "b":
                break
            elif choice == "1":
                city = input(f"  Add city: ").strip()
                if city and city.lower() not in [c.lower() for c in self.tracked_cities]:
                    self.tracked_cities.append(city.title())
                    print(f"  {C.BRIGHT_GREEN}✅ Added {city.title()}{C.RESET}")
            elif choice == "2":
                if not self.tracked_cities:
                    print(f"  {C.YELLOW}No cities in session. Add some first.{C.RESET}")
                else:
                    for city in self.tracked_cities:
                        print(f"\n  {C.DIM}Fetching {city}...{C.RESET}")
                        try:
                            weather = self.api.get_current_weather(city)
                            display_weather(weather, show_alerts=False)
                            self.storage.save(weather)
                        except WeatherAPIError as e:
                            print(f"  {C.RED}❌ {city}: {e}{C.RESET}")
                input(f"\n  {C.DIM}Press Enter to continue...{C.RESET}")
            elif choice == "3":
                self._compare_cities()
            elif choice == "4":
                self.tracked_cities = []
                print(f"  {C.BRIGHT_GREEN}✅ Session cleared.{C.RESET}")

    def _compare_cities(self):
        """Compare latest temperatures across tracked cities."""
        if not self.tracked_cities:
            print(f"  {C.YELLOW}No session cities to compare.{C.RESET}")
            input(f"\n  {C.DIM}Press Enter...{C.RESET}")
            return

        results = []
        for city in self.tracked_cities:
            try:
                w = self.api.get_current_weather(city)
                results.append(w)
            except WeatherAPIError:
                pass

        if not results:
            return

        results.sort(key=lambda r: r["temperature"], reverse=True)
        hr("═", 55, C.BRIGHT_YELLOW)
        print(f"  {C.BRIGHT_YELLOW}{C.BOLD}🌡  CITY TEMPERATURE COMPARISON{C.RESET}")
        hr("─", 55)
        for i, r in enumerate(results):
            bar_len = max(1, int(r["temperature"] / 2))
            bar = "█" * min(bar_len, 25)
            icon = get_condition_icon(r["condition"])
            rank_color = [C.BRIGHT_RED, C.BRIGHT_YELLOW, C.BRIGHT_GREEN].get(i, C.WHITE) if i < 3 else C.WHITE
            print(f"  {rank_color}{i+1}. {r['city']:>15}{C.RESET}  {icon}  "
                  f"{C.BRIGHT_YELLOW}{r['temperature']:>5.1f}°C{C.RESET}  {C.DIM}{bar}{C.RESET}")
        hr("═", 55, C.BRIGHT_YELLOW)
        input(f"\n  {C.DIM}Press Enter to continue...{C.RESET}")

    def menu_settings(self):
        header()
        print(f"  {C.BRIGHT_MAGENTA}{C.BOLD}⚙️  SETTINGS{C.RESET}\n")

        config = Config.load()
        print(f"  {C.BOLD}Current Config:{C.RESET}")
        print(f"  API Key:  {'*' * 8 + config['api_key'][-4:] if config['api_key'] else C.RED + 'Not set' + C.RESET}")
        print(f"  Units:    {config['units']}")
        print(f"  Max Records: {config['max_history_records']}\n")

        print(f"  {C.CYAN}[1]{C.RESET} Set API Key")
        print(f"  {C.CYAN}[2]{C.RESET} Toggle units (metric/imperial)")
        print(f"  {C.CYAN}[3]{C.RESET} Set max history records")
        print(f"  {C.CYAN}[b]{C.RESET} Back")

        choice = input(f"\n  Choice: ").strip()
        if choice == "1":
            key = input(f"  Enter OpenWeatherMap API key: ").strip()
            if key:
                Config.save_api_key(key)
                self.api = WeatherAPI()
                print(f"  {C.BRIGHT_GREEN}✅ API key saved!{C.RESET}")
        elif choice == "2":
            config["units"] = "imperial" if config["units"] == "metric" else "metric"
            Config.save(config)
            self.api = WeatherAPI()
            unit_label = "°F" if config["units"] == "imperial" else "°C"
            print(f"  {C.BRIGHT_GREEN}✅ Units set to {config['units']} ({unit_label}){C.RESET}")
        elif choice == "3":
            val = input(f"  Max records (current: {config['max_history_records']}): ").strip()
            if val.isdigit():
                config["max_history_records"] = int(val)
                Config.save(config)
                print(f"  {C.BRIGHT_GREEN}✅ Updated to {val} records.{C.RESET}")

        input(f"\n  {C.DIM}Press Enter to continue...{C.RESET}")
