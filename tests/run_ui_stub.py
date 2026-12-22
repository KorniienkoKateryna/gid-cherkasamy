"""Запуск інтерфейсу з ЗАГЛУШКАМИ (без моделі й без ключа): лише щоб перевірити вигляд і кнопки.
python -X utf8 tests/run_ui_stub.py"""
import json
import re
import sys
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

# заглушка пошуку: збіг слів
stub_r = types.ModuleType("retriever")
class Retriever:
    def __init__(self):
        self.docs = json.loads((ROOT / "data" / "corpus.json").read_text(encoding="utf-8"))
        self.chunks = [{"text": p, "source": d["source"]} for d in self.docs for p in d["text"].split("\n\n") if len(p) > 80]
    def search(self, q, k=4):
        words = set(re.findall(r"\w{4,}", q.lower()))
        scored = sorted(self.chunks, key=lambda c: -len(words & set(re.findall(r"\w{4,}", c["text"].lower()))))
        return [c | {"score": 0.8} for c in scored[:k]]
stub_r.Retriever = Retriever
sys.modules["retriever"] = stub_r

# заглушка моделі: спершу викликає інструмент, потім дає фінал
stub_l = types.ModuleType("llm")
class LLMUnavailable(Exception): ...
stub_l.LLMUnavailable = LLMUnavailable
stub_l.has_key = lambda: True
state = {"n": 0}
def chat(messages, temperature=0):
    state["n"] += 1
    last = messages[-1]["content"]
    if last.startswith("Результат інструмента"):
        return json.dumps({"final": "(заглушка) Знайдено в статтях, дивіться джерела нижче. [Черкаський замок]"}, ensure_ascii=False)
    if "погод" in last.lower():
        return '{"tool": "get_weather", "args": {"day": 0}}'
    return json.dumps({"tool": "search_docs", "args": {"question": last}}, ensure_ascii=False)
stub_l.chat = chat
sys.modules["llm"] = stub_l

import app
app.demo.launch(server_port=7861, prevent_thread_lock=False)
