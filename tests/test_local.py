"""Швидкі перевірки без моделі й без ML-пакетів: інструменти, парсер, цикл агента на заглушці LLM.
Запуск з папки Project:  python -X utf8 tests/test_local.py"""
import json
import sys
import types
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

# заглушка модуля llm, щоб не потрібен був пакет openai і ключ
fake = types.ModuleType("llm")
class LLMUnavailable(Exception): ...
fake.LLMUnavailable = LLMUnavailable
fake.SCRIPT = []
def chat(messages, temperature=0):
    return fake.SCRIPT.pop(0)
fake.chat = chat
sys.modules["llm"] = fake

import agent as agent_mod
from tools import Toolbox


class FakeRetriever:
    def search(self, q, k=4):
        return [{"text": "Замок збудовано 1490-х.", "source": "Черкаський замок", "score": 0.9}]


tb = Toolbox(FakeRetriever())

# 1. парсер
assert agent_mod.parse_action('```json\n{"final": "ок"}\n```') == {"final": "ок"}
assert agent_mod.parse_action('Ось: {"tool": "get_weather", "args": {"day": 1}} дякую')["tool"] == "get_weather"
assert agent_mod.parse_action("просто текст") is None
assert agent_mod.parse_action("{зламаний json") is None

# 2. перевірка вводу
assert "запитання" in agent_mod.check_question("   ").lower()
assert agent_mod.check_question("12345 !!!") is not None
assert agent_mod.check_question("x" * 2000) is not None
assert agent_mod.check_question("Що таке замок?") is None

# 3. список місць
out = tb.list_places(indoor=True)
assert "Краєзнавчий музей" in out and "Зоопарк" not in out, out
assert "Нічого не знайдено" in tb.list_places(category="космодром")

# 4. маршрут
r = tb.build_route(["Зоопарк", "замок", "Краєзнавчий музей", "Космодром"], "09:30")
print(r)
assert "09:30" in r and "Не знайдено" in r and "Завершення" in r
assert "Краєзнавчий музей" in r
assert tb.build_route([], "10:00").startswith("Не вказано")
assert "Жодного" in tb.build_route(["Космодром"])
assert "Завершення" in tb.build_route("замок, зоопарк", "ранок")        # рядок і поганий час

# 5. погода (потрібен інтернет; якщо його немає - інструмент має чемно відповісти)
w = tb.get_weather(0)
print(w)
assert "°C" in w or "Не вдалося" in w
assert tb.get_weather("abc")                                           # не падає на поганих аргументах

# 6. невідомий інструмент і погані аргументи
assert "Невідомий" in tb.run("hack", {})
assert "Замок" in tb.run("search_docs", {"питання": "замок"})          # інша назва єдиного аргументу
assert "°C" in tb.run("get_weather", {"foo": 1, "bar": 2}) or "Не вдалося" in tb.run("get_weather", {"foo": 1, "bar": 2})

# 7. цикл агента: інструмент -> фінал
ag = agent_mod.GuideAgent(tb)
fake.SCRIPT = ['{"tool": "search_docs", "args": {"question": "замок"}}',
               '{"final": "Замок збудовано в 1490-х. [Черкаський замок]"}']
res = ag.run("Коли збудовано замок?")
assert res.answer.startswith("Замок") and len(res.trace) == 1 and res.sources[0]["source"] == "Черкаський замок"

# 8. модель відповіла звичайним текстом
fake.SCRIPT = ["Привіт!"]
assert ag.run("Привіт").answer == "Привіт!"

# 9. порожній ввід не викликає модель
fake.SCRIPT = []
assert "запитання" in ag.run("").answer.lower()

# 10. зациклення: модель без кінця просить інструмент -> зупинка за MAX_STEPS і остаточна відповідь
fake.SCRIPT = ['{"tool": "get_weather", "args": {"day": 0}}'] * agent_mod.MAX_STEPS + ['{"final": "підсумок"}']
res = ag.run("Що там з погодою?")
assert res.answer == "підсумок" and len(res.trace) == agent_mod.MAX_STEPS

# 11. помилка моделі
def boom(messages, temperature=0):
    raise LLMUnavailable("тест")
fake.chat = boom
assert "не вдалося" in ag.run("Привіт").answer.lower()

print("ВСІ ПЕРЕВІРКИ ПРОЙДЕНО")
