"""
Tkinter GUI Dashboard for Weather Tracker.
Full-featured visual interface with charts and auto-refresh.
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import threading
import time
from datetime import datetime
from .api import WeatherAPI, WeatherAPIError
from .storage import WeatherStorage
from .config import Config


DARK_BG = "#0d1117"
PANEL_BG = "#161b22"
BORDER = "#30363d"
TEXT_PRIMARY = "#e6edf3"
TEXT_SECONDARY = "#8b949e"
ACCENT_BLUE = "#58a6ff"
ACCENT_GREEN = "#3fb950"
ACCENT_YELLOW = "#d29922"
ACCENT_RED = "#f85149"
ACCENT_PURPLE = "#bc8cff"

FONT_TITLE = ("Segoe UI", 22, "bold")
FONT_HEADING = ("Segoe UI", 13, "bold")
FONT_BODY = ("Segoe UI", 10)
FONT_SMALL = ("Segoe UI", 9)
FONT_MONO = ("Consolas", 10)


def condition_to_emoji(condition: str) -> str:
    return {
        "Clear": "☀", "Clouds": "☁", "Rain": "🌧", "Drizzle": "🌦",
        "Thunderstorm": "⛈", "Snow": "❄", "Mist": "🌫", "Fog": "🌫",
        "Haze": "🌫", "Dust": "💨", "Tornado": "🌪"
    }.get(condition, "🌡")


class StyledFrame(tk.Frame):
    def __init__(self, master, bg=PANEL_BG, **kwargs):
        super().__init__(master, bg=bg, **kwargs)


class WeatherGUI:
    def __init__(self):
        self.api = WeatherAPI()
        self.storage = WeatherStorage()
        self.auto_refresh = False
        self.refresh_thread = None
        self.tracked_cities = []
        self.current_weather = None

        self.root = tk.Tk()
        self.root.title("🌤 Weather Tracker Dashboard")
        self.root.geometry("1100x720")
        self.root.configure(bg=DARK_BG)
        self.root.resizable(True, True)

        self._setup_styles()
        self._build_ui()

    def _setup_styles(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Dark.TNotebook", background=DARK_BG, borderwidth=0)
        style.configure("Dark.TNotebook.Tab",
                        background=PANEL_BG, foreground=TEXT_SECONDARY,
                        padding=(15, 8), font=FONT_BODY)
        style.map("Dark.TNotebook.Tab",
                  background=[("selected", ACCENT_BLUE)],
                  foreground=[("selected", "#000")])
        style.configure("Treeview",
                        background=PANEL_BG, foreground=TEXT_PRIMARY,
                        fieldbackground=PANEL_BG, rowheight=26, font=FONT_BODY)
        style.configure("Treeview.Heading",
                        background=BORDER, foreground=TEXT_PRIMARY, font=("Segoe UI", 10, "bold"))
        style.map("Treeview", background=[("selected", ACCENT_BLUE)])

    def _build_ui(self):
        # Header
        hdr = StyledFrame(self.root, bg=PANEL_BG, padx=20, pady=12)
        hdr.pack(fill="x")
        tk.Label(hdr, text="🌤  Weather Tracker", font=FONT_TITLE,
                 bg=PANEL_BG, fg=ACCENT_BLUE).pack(side="left")
        self.status_label = tk.Label(hdr, text="Ready", font=FONT_SMALL,
                                      bg=PANEL_BG, fg=TEXT_SECONDARY)
        self.status_label.pack(side="right", padx=10)

        # Input bar
        bar = StyledFrame(self.root, bg=DARK_BG, padx=16, pady=8)
        bar.pack(fill="x")

        tk.Label(bar, text="City:", font=FONT_BODY, bg=DARK_BG, fg=TEXT_SECONDARY).pack(side="left")
        self.city_var = tk.StringVar()
        city_entry = tk.Entry(bar, textvariable=self.city_var, font=FONT_BODY,
                               bg=PANEL_BG, fg=TEXT_PRIMARY, insertbackground=ACCENT_BLUE,
                               relief="flat", width=22, bd=6)
        city_entry.pack(side="left", padx=8)
        city_entry.bind("<Return>", lambda e: self.fetch_weather())

        self._btn(bar, "🔍 Get Weather", self.fetch_weather, ACCENT_BLUE).pack(side="left", padx=4)
        self._btn(bar, "📅 Forecast", self.fetch_forecast, ACCENT_PURPLE).pack(side="left", padx=4)
        self._btn(bar, "➕ Track City", self.add_tracked_city, ACCENT_GREEN).pack(side="left", padx=4)

        self.refresh_btn = self._btn(bar, "⟳ Auto-Refresh OFF", self.toggle_auto_refresh, ACCENT_YELLOW)
        self.refresh_btn.pack(side="left", padx=4)

        # Notebook
        self.notebook = ttk.Notebook(self.root, style="Dark.TNotebook")
        self.notebook.pack(fill="both", expand=True, padx=8, pady=(0, 8))

        self._build_tab_current()
        self._build_tab_history()
        self._build_tab_stats()
        self._build_tab_multicities()

    def _btn(self, parent, text, cmd, color=ACCENT_BLUE):
        btn = tk.Button(parent, text=text, command=cmd, font=FONT_SMALL,
                        bg=color, fg="#000", relief="flat", padx=10, pady=4,
                        cursor="hand2", activebackground=color)
        return btn

    def _build_tab_current(self):
        frame = StyledFrame(self.root, bg=DARK_BG)
        self.notebook.add(frame, text="  🌡 Current  ")

        # Left: weather info
        left = StyledFrame(frame, bg=PANEL_BG)
        left.pack(side="left", fill="both", expand=True, padx=(0, 4), pady=4)

        self.icon_label = tk.Label(left, text="☁", font=("Segoe UI", 64),
                                    bg=PANEL_BG, fg=ACCENT_BLUE)
        self.icon_label.pack(pady=(20, 0))

        self.temp_label = tk.Label(left, text="--°C", font=("Segoe UI", 48, "bold"),
                                    bg=PANEL_BG, fg=ACCENT_YELLOW)
        self.temp_label.pack()

        self.city_label = tk.Label(left, text="--", font=FONT_HEADING,
                                    bg=PANEL_BG, fg=TEXT_PRIMARY)
        self.city_label.pack()

        self.desc_label = tk.Label(left, text="No data", font=FONT_BODY,
                                    bg=PANEL_BG, fg=TEXT_SECONDARY)
        self.desc_label.pack(pady=(0, 20))

        # Right: details grid
        right = StyledFrame(frame, bg=PANEL_BG)
        right.pack(side="left", fill="both", expand=True, padx=(4, 0), pady=4)

        self.detail_labels = {}
        details = [
            ("feels_like", "🤔 Feels Like"),
            ("humidity", "💧 Humidity"),
            ("wind", "🌬 Wind"),
            ("pressure", "🔽 Pressure"),
            ("visibility", "👁 Visibility"),
            ("cloudiness", "☁ Cloudiness"),
            ("sunrise", "🌅 Sunrise"),
            ("sunset", "🌇 Sunset"),
            ("min_max", "📊 Min / Max"),
        ]

        for i, (key, label) in enumerate(details):
            row = StyledFrame(right, bg=PANEL_BG)
            row.pack(fill="x", padx=20, pady=5)
            tk.Label(row, text=label, font=FONT_SMALL, bg=PANEL_BG,
                     fg=TEXT_SECONDARY, width=16, anchor="w").pack(side="left")
            val_lbl = tk.Label(row, text="--", font=FONT_BODY, bg=PANEL_BG,
                               fg=TEXT_PRIMARY, anchor="w")
            val_lbl.pack(side="left")
            self.detail_labels[key] = val_lbl

        # Alerts area
        self.alerts_frame = StyledFrame(frame, bg=DARK_BG)
        self.alerts_frame.pack(side="bottom", fill="x", pady=(4, 0))

    def _build_tab_history(self):
        frame = StyledFrame(self.root, bg=DARK_BG)
        self.notebook.add(frame, text="  📜 History  ")

        # Filter bar
        fbar = StyledFrame(frame, bg=DARK_BG)
        fbar.pack(fill="x", padx=8, pady=8)

        tk.Label(fbar, text="City:", font=FONT_SMALL, bg=DARK_BG, fg=TEXT_SECONDARY).pack(side="left")
        self.hist_city_var = tk.StringVar()
        tk.Entry(fbar, textvariable=self.hist_city_var, font=FONT_SMALL,
                 bg=PANEL_BG, fg=TEXT_PRIMARY, insertbackground=ACCENT_BLUE,
                 relief="flat", width=18, bd=4).pack(side="left", padx=4)

        tk.Label(fbar, text="Days:", font=FONT_SMALL, bg=DARK_BG, fg=TEXT_SECONDARY).pack(side="left", padx=(8, 0))
        self.hist_days_var = tk.StringVar(value="7")
        tk.Entry(fbar, textvariable=self.hist_days_var, font=FONT_SMALL,
                 bg=PANEL_BG, fg=TEXT_PRIMARY, insertbackground=ACCENT_BLUE,
                 relief="flat", width=5, bd=4).pack(side="left", padx=4)

        self._btn(fbar, "🔍 Filter", self.load_history, ACCENT_BLUE).pack(side="left", padx=8)
        self._btn(fbar, "📤 Export CSV", self.export_csv, ACCENT_GREEN).pack(side="left")

        # Treeview
        cols = ("Timestamp", "City", "Temp", "Feels Like", "Humidity", "Wind", "Condition")
        self.history_tree = ttk.Treeview(frame, columns=cols, show="headings", height=22)
        widths = [160, 120, 80, 90, 80, 90, 120]
        for col, w in zip(cols, widths):
            self.history_tree.heading(col, text=col)
            self.history_tree.column(col, width=w, anchor="center")

        scrollbar = ttk.Scrollbar(frame, orient="vertical", command=self.history_tree.yview)
        self.history_tree.configure(yscrollcommand=scrollbar.set)

        self.history_tree.pack(side="left", fill="both", expand=True, padx=(8, 0), pady=(0, 8))
        scrollbar.pack(side="left", fill="y", pady=(0, 8))

    def _build_tab_stats(self):
        frame = StyledFrame(self.root, bg=DARK_BG)
        self.notebook.add(frame, text="  📊 Statistics  ")

        # Controls
        ctrl = StyledFrame(frame, bg=DARK_BG)
        ctrl.pack(fill="x", padx=8, pady=8)

        tk.Label(ctrl, text="City:", font=FONT_SMALL, bg=DARK_BG, fg=TEXT_SECONDARY).pack(side="left")
        self.stats_city_var = tk.StringVar()
        tk.Entry(ctrl, textvariable=self.stats_city_var, font=FONT_SMALL,
                 bg=PANEL_BG, fg=TEXT_PRIMARY, insertbackground=ACCENT_BLUE,
                 relief="flat", width=18, bd=4).pack(side="left", padx=4)

        tk.Label(ctrl, text="Days:", font=FONT_SMALL, bg=DARK_BG, fg=TEXT_SECONDARY).pack(side="left", padx=(8, 0))
        self.stats_days_var = tk.StringVar(value="7")
        tk.Entry(ctrl, textvariable=self.stats_days_var, font=FONT_SMALL,
                 bg=PANEL_BG, fg=TEXT_PRIMARY, insertbackground=ACCENT_BLUE,
                 relief="flat", width=5, bd=4).pack(side="left", padx=4)

        self._btn(ctrl, "📊 Analyze", self.load_stats, ACCENT_BLUE).pack(side="left", padx=8)
        self._btn(ctrl, "📈 Show Graph", self.show_graph, ACCENT_PURPLE).pack(side="left")

        # Stats display text area
        self.stats_text = tk.Text(frame, font=FONT_MONO, bg=PANEL_BG, fg=TEXT_PRIMARY,
                                   relief="flat", padx=20, pady=15, state="disabled",
                                   wrap="word")
        self.stats_text.pack(fill="both", expand=True, padx=8, pady=(0, 8))

    def _build_tab_multicities(self):
        frame = StyledFrame(self.root, bg=DARK_BG)
        self.notebook.add(frame, text="  🏙 Multi-City  ")

        # Top bar
        top = StyledFrame(frame, bg=DARK_BG)
        top.pack(fill="x", padx=8, pady=8)
        self._btn(top, "🔄 Refresh All", self.refresh_all_cities, ACCENT_BLUE).pack(side="left")
        self._btn(top, "🗑 Clear All", self.clear_tracked_cities, ACCENT_RED).pack(side="left", padx=8)

        # City cards grid
        self.cities_frame = StyledFrame(frame, bg=DARK_BG)
        self.cities_frame.pack(fill="both", expand=True, padx=8, pady=(0, 8))

    def _update_current_display(self, weather: dict):
        """Update the current weather tab with new data."""
        self.current_weather = weather
        icon = condition_to_emoji(weather["condition"])
        self.icon_label.config(text=icon)
        self.temp_label.config(text=f"{weather['temperature']}°C")
        self.city_label.config(text=f"{weather['city']}, {weather['country']}")
        self.desc_label.config(text=weather["description"])

        d = self.detail_labels
        d["feels_like"].config(text=f"{weather['feels_like']}°C")
        d["humidity"].config(text=f"{weather['humidity']}%")
        d["wind"].config(text=f"{weather['wind_speed']} m/s")
        d["pressure"].config(text=f"{weather['pressure']} hPa")
        d["visibility"].config(text=f"{weather['visibility']} km")
        d["cloudiness"].config(text=f"{weather['cloudiness']}%")
        d["sunrise"].config(text=weather["sunrise"])
        d["sunset"].config(text=weather["sunset"])
        d["min_max"].config(text=f"{weather['temp_min']}°C / {weather['temp_max']}°C")

        # Clear and show alerts
        for widget in self.alerts_frame.winfo_children():
            widget.destroy()

        alerts = self.api.check_alerts(weather)
        for alert in alerts:
            tk.Label(self.alerts_frame, text=f"  ⚠ {alert}",
                     font=FONT_SMALL, bg=ACCENT_RED, fg="white", pady=4).pack(fill="x")

    def fetch_weather(self):
        city = self.city_var.get().strip()
        if not city:
            messagebox.showwarning("Input Required", "Please enter a city name.")
            return

        self._set_status(f"Fetching weather for {city}...")

        def task():
            try:
                weather = self.api.get_current_weather(city)
                self.storage.save(weather)
                self.root.after(0, lambda: self._update_current_display(weather))
                self.root.after(0, lambda: self._set_status(f"✅ Updated: {city}, {weather['country']}"))
            except WeatherAPIError as e:
                self.root.after(0, lambda: messagebox.showerror("Error", str(e)))
                self.root.after(0, lambda: self._set_status("❌ Error fetching weather"))

        threading.Thread(target=task, daemon=True).start()

    def fetch_forecast(self):
        city = self.city_var.get().strip()
        if not city:
            messagebox.showwarning("Input Required", "Please enter a city name.")
            return

        def task():
            try:
                forecasts = self.api.get_forecast(city)
                self.root.after(0, lambda: self._show_forecast_window(city, forecasts))
            except WeatherAPIError as e:
                self.root.after(0, lambda: messagebox.showerror("Error", str(e)))

        threading.Thread(target=task, daemon=True).start()

    def _show_forecast_window(self, city: str, forecasts: list):
        win = tk.Toplevel(self.root)
        win.title(f"📅 5-Day Forecast — {city}")
        win.geometry("680x500")
        win.configure(bg=PANEL_BG)

        tk.Label(win, text=f"📅 Forecast for {city}", font=FONT_HEADING,
                 bg=PANEL_BG, fg=ACCENT_BLUE).pack(pady=12)

        cols = ("Date/Time", "Temp", "Humidity", "Wind", "Condition")
        tree = ttk.Treeview(win, columns=cols, show="headings", height=18)
        for col in cols:
            tree.heading(col, text=col)
            tree.column(col, width=120, anchor="center")

        for item in forecasts[:16]:
            tree.insert("", "end", values=(
                item["datetime"], f"{item['temperature']}°C",
                f"{item['humidity']}%", f"{item['wind_speed']} m/s",
                item["condition"]
            ))

        sb = ttk.Scrollbar(win, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=sb.set)
        tree.pack(side="left", fill="both", expand=True, padx=(8, 0), pady=(0, 8))
        sb.pack(side="left", fill="y", pady=(0, 8))

    def load_history(self):
        city = self.hist_city_var.get().strip() or None
        days_str = self.hist_days_var.get().strip()
        days = int(days_str) if days_str.isdigit() else None

        records = self.storage.get_history(city=city, days=days)

        for row in self.history_tree.get_children():
            self.history_tree.delete(row)

        for rec in records:
            self.history_tree.insert("", "end", values=(
                rec.get("timestamp", "")[:16],
                rec.get("city", ""),
                f"{rec.get('temperature', '?')}°C",
                f"{rec.get('feels_like', '?')}°C",
                f"{rec.get('humidity', '?')}%",
                f"{rec.get('wind_speed', '?')} m/s",
                rec.get("condition", "")
            ))
        self._set_status(f"Loaded {len(records)} history records.")

    def export_csv(self):
        path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV", "*.csv")],
            initialfile="weather_export.csv"
        )
        if path:
            city = self.hist_city_var.get().strip() or None
            success = self.storage.export_csv(path, city=city)
            if success:
                messagebox.showinfo("Exported", f"Data exported to:\n{path}")
            else:
                messagebox.showwarning("No Data", "No records to export.")

    def load_stats(self):
        city = self.stats_city_var.get().strip() or None
        days_str = self.stats_days_var.get().strip()
        days = int(days_str) if days_str.isdigit() else 7

        stats = self.storage.get_statistics(city=city, days=days)

        self.stats_text.config(state="normal")
        self.stats_text.delete("1.0", "end")

        if not stats:
            self.stats_text.insert("end", "No data available for the selected filters.\n")
        else:
            t, h, w = stats["temperature"], stats["humidity"], stats["wind_speed"]
            text = f"""
📊 Weather Statistics — {stats['city']}
{'=' * 50}
Period: Last {stats['period_days']} days
Records: {stats['record_count']}

🌡  Temperature (°C):
   Min: {t['min']}   Max: {t['max']}   Avg: {t['avg']}

💧 Humidity (%):
   Min: {h['min']}   Max: {h['max']}   Avg: {h['avg']}

🌬  Wind Speed (m/s):
   Min: {w['min']}   Max: {w['max']}   Avg: {w['avg']}

Most Common Condition: {stats['most_common_condition']}

Conditions Breakdown:
"""
            for cond, count in sorted(stats["conditions_breakdown"].items(),
                                       key=lambda x: x[1], reverse=True):
                bar = "█" * min(count, 40)
                text += f"  {cond:<20} {bar} ({count})\n"

            self.stats_text.insert("end", text)

        self.stats_text.config(state="disabled")

    def show_graph(self):
        city = self.stats_city_var.get().strip() or None
        days_str = self.stats_days_var.get().strip()
        days = int(days_str) if days_str.isdigit() else 7

        try:
            import matplotlib.pyplot as plt
            import matplotlib.dates as mdates

            records = self.storage.get_history(city=city, days=days)
            if not records:
                messagebox.showwarning("No Data", "No records to display.")
                return

            records = sorted(records, key=lambda r: r.get("timestamp", ""))
            dates = [datetime.fromisoformat(r["timestamp"]) for r in records]
            temps = [r["temperature"] for r in records]
            humidities = [r["humidity"] for r in records]

            fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 7), sharex=True)
            fig.patch.set_facecolor(DARK_BG)
            title = f"Trends: {city or 'All Cities'} — Last {days} days"
            fig.suptitle(title, color=TEXT_PRIMARY, fontsize=14, fontweight="bold")

            for ax, data, color, label in [
                (ax1, temps, ACCENT_YELLOW, "Temperature (°C)"),
                (ax2, humidities, ACCENT_BLUE, "Humidity (%)")
            ]:
                ax.set_facecolor(PANEL_BG)
                ax.plot(dates, data, color=color, linewidth=2, marker="o", markersize=3)
                ax.fill_between(dates, data, alpha=0.12, color=color)
                ax.set_ylabel(label, color=TEXT_PRIMARY)
                ax.tick_params(colors=TEXT_SECONDARY)
                for spine in ax.spines.values():
                    spine.set_color(BORDER)
                ax.grid(True, alpha=0.15, color=BORDER)

            ax2.xaxis.set_major_formatter(mdates.DateFormatter("%m-%d %H:%M"))
            plt.xticks(rotation=30, color=TEXT_SECONDARY)
            plt.tight_layout()
            plt.show()

        except ImportError:
            messagebox.showerror("Missing Library",
                                  "matplotlib is required for graphs.\nRun: pip install matplotlib")

    def add_tracked_city(self):
        city = self.city_var.get().strip()
        if not city:
            messagebox.showwarning("Input Required", "Enter a city to track.")
            return
        if city.lower() not in [c.lower() for c in self.tracked_cities]:
            self.tracked_cities.append(city.title())
            self._render_city_cards()
            self._set_status(f"Added {city.title()} to multi-city tracker.")

    def refresh_all_cities(self):
        if not self.tracked_cities:
            messagebox.showinfo("No Cities", "Add cities to the tracker first.")
            return

        def task():
            for city in self.tracked_cities:
                try:
                    w = self.api.get_current_weather(city)
                    self.storage.save(w)
                except WeatherAPIError:
                    pass
            self.root.after(0, self._render_city_cards_with_data)

        threading.Thread(target=task, daemon=True).start()

    def _render_city_cards(self):
        for widget in self.cities_frame.winfo_children():
            widget.destroy()

        for city in self.tracked_cities:
            card = StyledFrame(self.cities_frame, bg=PANEL_BG)
            card.pack(side="left", fill="both", expand=True, padx=6, pady=6)
            tk.Label(card, text=city, font=FONT_HEADING, bg=PANEL_BG,
                     fg=ACCENT_BLUE).pack(pady=(12, 4))
            tk.Label(card, text="Loading...", font=FONT_BODY, bg=PANEL_BG,
                     fg=TEXT_SECONDARY).pack()

    def _render_city_cards_with_data(self):
        for widget in self.cities_frame.winfo_children():
            widget.destroy()

        for city in self.tracked_cities:
            records = self.storage.get_history(city=city, limit=1)
            card = StyledFrame(self.cities_frame, bg=PANEL_BG)
            card.pack(side="left", fill="both", expand=True, padx=6, pady=6)

            if records:
                r = records[0]
                icon = condition_to_emoji(r["condition"])
                temp_color = ACCENT_RED if r["temperature"] > 30 else (
                    ACCENT_BLUE if r["temperature"] < 10 else ACCENT_YELLOW)
                tk.Label(card, text=icon, font=("Segoe UI", 36), bg=PANEL_BG,
                         fg=ACCENT_BLUE).pack(pady=(12, 0))
                tk.Label(card, text=city, font=FONT_HEADING, bg=PANEL_BG,
                         fg=TEXT_PRIMARY).pack()
                tk.Label(card, text=f"{r['temperature']}°C", font=("Segoe UI", 24, "bold"),
                         bg=PANEL_BG, fg=temp_color).pack()
                tk.Label(card, text=r["description"], font=FONT_SMALL,
                         bg=PANEL_BG, fg=TEXT_SECONDARY).pack()
                tk.Label(card, text=f"💧{r['humidity']}%  🌬{r['wind_speed']}m/s",
                         font=FONT_SMALL, bg=PANEL_BG, fg=TEXT_SECONDARY).pack(pady=(4, 12))
            else:
                tk.Label(card, text=city, font=FONT_HEADING, bg=PANEL_BG,
                         fg=TEXT_PRIMARY).pack(pady=(12, 4))
                tk.Label(card, text="No data", font=FONT_BODY, bg=PANEL_BG,
                         fg=TEXT_SECONDARY).pack(pady=(0, 12))

    def clear_tracked_cities(self):
        self.tracked_cities = []
        for widget in self.cities_frame.winfo_children():
            widget.destroy()

    def toggle_auto_refresh(self):
        self.auto_refresh = not self.auto_refresh
        if self.auto_refresh:
            self.refresh_btn.config(text="⟳ Auto-Refresh ON", bg=ACCENT_GREEN)
            self._start_auto_refresh()
        else:
            self.refresh_btn.config(text="⟳ Auto-Refresh OFF", bg=ACCENT_YELLOW)

    def _start_auto_refresh(self):
        def task():
            while self.auto_refresh:
                if self.current_weather:
                    city = self.current_weather["city"]
                    try:
                        weather = self.api.get_current_weather(city)
                        self.storage.save(weather)
                        self.root.after(0, lambda w=weather: self._update_current_display(w))
                        self.root.after(0, lambda: self._set_status(f"🔄 Auto-refreshed: {city}"))
                    except WeatherAPIError:
                        pass
                interval = Config.load()["auto_refresh_interval"]
                time.sleep(interval)

        self.refresh_thread = threading.Thread(target=task, daemon=True)
        self.refresh_thread.start()

    def _set_status(self, msg: str):
        ts = datetime.now().strftime("%H:%M:%S")
        self.status_label.config(text=f"{ts} — {msg}")

    def run(self):
        self.load_history()
        self.root.mainloop()
