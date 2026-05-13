#!/usr/bin/env python3
"""
Weather Tracker - Main Entry Point
Supports both CLI and GUI modes.
"""

import sys
import argparse
from modules.cli import WeatherCLI
from modules.config import Config


def main():
    parser = argparse.ArgumentParser(
        description="🌤 Weather Tracker - Real-time weather monitoring",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py             # Launch interactive CLI menu
  python main.py --gui       # Launch Tkinter GUI dashboard
  python main.py --city London  # Quick weather lookup
        """
    )
    parser.add_argument("--gui", action="store_true", help="Launch GUI dashboard")
    parser.add_argument("--city", type=str, help="Quick weather lookup for a city")
    parser.add_argument("--api-key", type=str, help="Set OpenWeatherMap API key")

    args = parser.parse_args()

    if args.api_key:
        Config.save_api_key(args.api_key)
        print(f"✅ API key saved successfully.")
        return

    if args.gui:
        try:
            from modules.gui import WeatherGUI
            app = WeatherGUI()
            app.run()
        except ImportError as e:
            print(f"❌ GUI requires tkinter: {e}")
            sys.exit(1)
    elif args.city:
        cli = WeatherCLI()
        cli.quick_lookup(args.city)
    else:
        cli = WeatherCLI()
        cli.run()


if __name__ == "__main__":
    main()
