"""Збирає дані проєкту з української Вікіпедії і зберігає знімок у data/.

Запуск (потрібен лише пакет requests):  python build_data.py
Результат:
  data/corpus.json  - тексти статей (джерело для RAG)
  data/places.json  - місця для маршрутів: категорія, тривалість, координати
Знімок лежить у репозиторії, тому застосунок не залежить від Вікіпедії під час роботи
і результати оцінки можна відтворити.
"""
import csv
import json
import time
from pathlib import Path

import requests

API = "https://uk.wikipedia.org/w/api.php"
HEADERS = {"User-Agent": "Cherkasy-guide-student-project/1.0 (educational, ChNU)"}
HERE = Path(__file__).parent
DATA = HERE / "data"

# Статті з Lab 5 (7 шт.) + статті про місця для прогулянок і маршрутів
TITLES = [
    "Черкаси", "Історія Черкас", "Черкаський замок",
    "Черкаський обласний краєзнавчий музей", "Черкаська обласна філармонія",
    "Черкаський драматичний театр", "Черкаський зоологічний парк",
    "Бульвар Шевченка (Черкаси)", "Пам'ятник Богданові Хмельницькому (Черкаси)",
    "Черкаський художній музей", "Ботанічний сад Черкаського національного університету",
    "Черкаська обласна універсальна наукова бібліотека імені Тараса Шевченка",
    "Черкаський національний університет імені Богдана Хмельницького",
]


def get(params, retries=6):
    for attempt in range(retries):
        r = requests.get(API, params={"format": "json", "redirects": 1, **params},
                         headers=HEADERS, timeout=30)
        if r.status_code == 200:
            return r.json()
        time.sleep(5 * (attempt + 1))      # сервер просить не поспішати
    raise RuntimeError(f"Вікіпедія не відповіла: {params}")


def fetch_text(title):
    data = get({"action": "query", "titles": title, "prop": "extracts", "explaintext": 1})
    page = next(iter(data["query"]["pages"].values()))
    return None if "missing" in page else page.get("extract", "")


def fetch_coords(title):
    data = get({"action": "query", "titles": title, "prop": "coordinates"})
    page = next(iter(data["query"]["pages"].values()))
    c = page.get("coordinates")
    if not c:
        return None
    lat, lon = c[0]["lat"], c[0]["lon"]
    # перевірка: координати мають бути в межах Черкас (у Вікіпедії трапляються помилки,
    # наприклад у статті про філармонію точка стоїть біля Полтави)
    if not (49.35 <= lat <= 49.50 and 31.95 <= lon <= 32.15):
        print(f"  ! координати {lat}, {lon} поза Черкасами - відкинуто ({title})")
        return None
    return {"lat": lat, "lon": lon}


def main():
    DATA.mkdir(exist_ok=True)
    corpus = []
    for t in TITLES:
        text = fetch_text(t)
        if text is None:
            print("НЕ ЗНАЙДЕНО:", t)
            continue
        corpus.append({"source": t, "text": text})
        print(f"{len(text):>7}  {t}")
        time.sleep(1)
    (DATA / "corpus.json").write_text(json.dumps(corpus, ensure_ascii=False), encoding="utf-8")
    print("Усього символів:", sum(len(d["text"]) for d in corpus))

    places = []
    with open(HERE / "places.csv", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            row["duration_min"] = int(row["duration_min"])
            row["indoor"] = row["indoor"].strip().lower() == "yes"
            row["coords"] = fetch_coords(row["article"])
            time.sleep(1)
            places.append(row)
            print("координати:", row["name"], "->", row["coords"])
    (DATA / "places.json").write_text(json.dumps(places, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
