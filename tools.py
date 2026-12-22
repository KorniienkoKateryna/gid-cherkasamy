"""Інструменти агента: пошук у статтях (RAG), прогноз погоди, список місць, маршрут."""
import inspect
import json
import math
from datetime import datetime, timedelta
from pathlib import Path

import requests

HERE = Path(__file__).parent
CHERKASY = {"lat": 49.4444, "lon": 32.0598}

# Коди погоди WMO, які повертає Open-Meteo
WEATHER_CODES = {
    0: "ясно", 1: "переважно ясно", 2: "мінлива хмарність", 3: "хмарно",
    45: "туман", 48: "паморозний туман",
    51: "легка мряка", 53: "мряка", 55: "сильна мряка", 56: "паморозна мряка", 57: "сильна паморозна мряка",
    61: "невеликий дощ", 63: "дощ", 65: "сильний дощ", 66: "крижаний дощ", 67: "сильний крижаний дощ",
    71: "невеликий сніг", 73: "сніг", 75: "сильний сніг", 77: "снігова крупа",
    80: "невеликі зливи", 81: "зливи", 82: "сильні зливи", 85: "снігопад", 86: "сильний снігопад",
    95: "гроза", 96: "гроза з градом", 99: "сильна гроза з градом",
}
BAD_WEATHER = set(range(51, 68)) | {71, 73, 75, 77, 80, 81, 82, 85, 86, 95, 96, 99}
WEEKDAYS = ["понеділок", "вівторок", "середа", "четвер", "п'ятниця", "субота", "неділя"]


def haversine_km(a, b):
    """Відстань по прямій між двома точками (км)."""
    r = 6371.0
    p1, p2 = math.radians(a["lat"]), math.radians(b["lat"])
    dphi = p2 - p1
    dl = math.radians(b["lon"] - a["lon"])
    h = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(h))


class Toolbox:
    """Набір інструментів. Кожен інструмент приймає прості аргументи й повертає текст."""

    def __init__(self, retriever, places_path=None):
        self.retriever = retriever
        path = Path(places_path or HERE / "data" / "places.json")
        self.places = json.loads(path.read_text(encoding="utf-8"))
        self.sources = []                      # джерела, знайдені за поточне запитання
        self.registry = {
            "search_docs": (self.search_docs, 'question: str - знайти факти в статтях про Черкаси (історія, пам\'ятки, заклади, дати, імена)'),
            "get_weather": (self.get_weather, 'day: int - прогноз погоди в Черкасах (0 = сьогодні, 1 = завтра, ... до 6)'),
            "list_places": (self.list_places, 'category: str (необов\'язково), indoor: bool (необов\'язково) - місця для відвідування з тривалістю огляду'),
            "build_route": (self.build_route, 'places: list[str], start: str "ГГ:ХХ" - скласти маршрут з часом і переходами між назвами місць зі списку'),
        }

    # ---------- RAG ----------
    def search_docs(self, question="", k=4):
        question = str(question).strip()
        if not question:
            return "Порожнє питання для пошуку."
        found = self.retriever.search(question, int(k))
        self.sources += [{"source": c["source"], "score": round(c["score"], 3)} for c in found]
        return "\n\n".join(f"[{c['source']}] {' '.join(c['text'].split())}" for c in found)

    # ---------- погода ----------
    def get_weather(self, day=0):
        try:
            day = max(0, min(6, int(day)))
        except (TypeError, ValueError):
            day = 0
        try:
            r = requests.get("https://api.open-meteo.com/v1/forecast", timeout=15, params={
                "latitude": CHERKASY["lat"], "longitude": CHERKASY["lon"],
                "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_sum",
                "timezone": "Europe/Kyiv", "forecast_days": 7})
            r.raise_for_status()
            d = r.json()["daily"]
        except Exception as e:
            return f"Не вдалося отримати прогноз погоди ({type(e).__name__}). Скажи користувачу, що прогноз зараз недоступний."
        code = d["weather_code"][day]
        rain = d["precipitation_sum"][day] or 0
        bad = code in BAD_WEATHER or rain >= 1
        date = datetime.strptime(d["time"][day], "%Y-%m-%d")
        advice = ("краще плануй місця ПІД ДАХОМ (indoor)" if bad
                  else "погода годиться для прогулянок просто неба")
        return (f"{d['time'][day]} ({WEEKDAYS[date.weekday()]}): {WEATHER_CODES.get(code, 'невідомо')}, "
                f"від {d['temperature_2m_min'][day]:.0f} до {d['temperature_2m_max'][day]:.0f} °C, "
                f"опади {rain:.1f} мм. Порада: {advice}.")

    # ---------- місця ----------
    def list_places(self, category="", indoor=None):
        rows = self.places
        category = str(category or "").strip().lower()
        if category:
            rows = [p for p in rows if category in p["category"].lower() or category in p["name"].lower()]
        if indoor not in (None, "", "any"):
            want = str(indoor).strip().lower() in ("true", "1", "yes", "так", "indoor")
            rows = [p for p in rows if p["indoor"] == want]
        if not rows:
            cats = sorted({p["category"] for p in self.places})
            return "Нічого не знайдено. Доступні категорії: " + ", ".join(cats)
        return "\n".join(f"- {p['name']} | {p['category']} | {'під дахом' if p['indoor'] else 'просто неба'} | "
                         f"~{p['duration_min']} хв" + (f" | {p['note']}" if p.get("note") else "") for p in rows)

    def _find(self, name):
        n = str(name).strip().lower()
        for p in self.places:
            if p["name"].lower() == n:
                return p
        for p in self.places:                  # неточний збіг: «замок», «зоопарк»
            if n and (n in p["name"].lower() or p["name"].lower() in n):
                return p
        return None

    def build_route(self, places=None, start="10:00"):
        if isinstance(places, str):
            places = [x.strip() for x in places.split(",") if x.strip()]
        if not places:
            return "Не вказано місць. Спершу виклич list_places."
        try:
            now = datetime.strptime(str(start), "%H:%M")
        except ValueError:
            now = datetime.strptime("10:00", "%H:%M")
        chosen, missing = [], []
        for name in places:
            p = self._find(name)
            if p is None:
                missing.append(str(name))
            elif p not in chosen:
                chosen.append(p)
        if not chosen:
            return "Жодного з цих місць немає в списку: " + ", ".join(missing)

        # порядок: від першого місця до найближчого з наявних координат; без координат - у кінець
        with_xy = [p for p in chosen if p["coords"]]
        without_xy = [p for p in chosen if not p["coords"]]
        ordered = []
        if with_xy:
            cur = with_xy.pop(0)
            ordered.append(cur)
            while with_xy:
                cur = min(with_xy, key=lambda p: haversine_km(ordered[-1]["coords"], p["coords"]))
                with_xy.remove(cur)
                ordered.append(cur)
        ordered += without_xy

        lines, t, prev, total_move = [], now, None, 0
        for p in ordered:
            if prev is not None:
                if prev["coords"] and p["coords"]:
                    km = haversine_km(prev["coords"], p["coords"]) * 1.3      # вулиці не по прямій
                    mins = max(5, round(km / (4.5 if km <= 2 else 20) * 60) + (0 if km <= 2 else 5))
                    how = "пішки" if km <= 2 else "транспортом"
                    lines.append(f"   перехід ~{mins} хв ({how}, ~{km:.1f} км)")
                else:
                    mins = 15
                    lines.append("   перехід ~15 хв (приблизно: координат немає)")
                t += timedelta(minutes=mins)
                total_move += mins
            end = t + timedelta(minutes=p["duration_min"])
            lines.append(f"{t:%H:%M}-{end:%H:%M} {p['name']} ({p['category']}, {'під дахом' if p['indoor'] else 'просто неба'})")
            t, prev = end, p
        out = "\n".join(lines) + f"\nЗавершення о {t:%H:%M}; на переходи ~{total_move} хв."
        if t.hour >= 21:
            out += " Увага: маршрут завершується пізно."
        if missing:
            out += "\nНе знайдено в списку: " + ", ".join(missing)
        return out

    # ---------- запуск за назвою ----------
    def run(self, name, args):
        if name not in self.registry:
            return f"Невідомий інструмент «{name}». Доступні: {', '.join(self.registry)}."
        func = self.registry[name][0]
        try:
            if isinstance(args, dict):
                params = inspect.signature(func).parameters
                if any(k not in params for k in args):
                    # модель інколи вигадує іншу назву аргументу (наприклад «питання» замість question)
                    if len(args) == 1:
                        args = {next(iter(params)): next(iter(args.values()))}
                    else:
                        args = {k: v for k, v in args.items() if k in params}
                return func(**args)
            return func(args)
        except TypeError as e:
            return f"Неправильні аргументи для {name}: {e}"
        except Exception as e:
            return f"Помилка інструмента {name}: {type(e).__name__}"

    def describe(self):
        return "\n".join(f"- {name}({sig})" for name, (_, sig) in self.registry.items())
