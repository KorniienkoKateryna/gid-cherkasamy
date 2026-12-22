"""Збирає самодостатній Colab-зошит з файлів проєкту: python build_notebook.py"""
import json
from pathlib import Path

HERE = Path(__file__).parent
FILES = ["llm.py", "retriever.py", "tools.py", "agent.py", "evaluate.py", "app.py", "build_data.py", "places.csv"]
DATA = ["data/corpus.json", "data/places.json"]


def md(text):
    return {"cell_type": "markdown", "metadata": {}, "source": text.strip("\n").splitlines(keepends=True)}


def code(text):
    return {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [],
            "source": text.strip("\n").splitlines(keepends=True)}


cells = [
    md("""
# Підсумковий проєкт: «Гід Черкасами»
Дисципліна «Методи та системи штучного інтелекту». Застосунок Gradio: **RAG + агент з інструментами** (пошук у статтях, прогноз погоди, список місць, маршрут на день).

Зошит самодостатній: коди модулів записуються в файли нижче, дані збираються з Вікіпедії, далі оцінка якості й запуск застосунку.
Ключ Gemini береться з секретів Colab (`GEMINI_API_KEY`), у коді його немає.
"""),
    md("## 1. Встановлення"),
    code("%env HF_HUB_DISABLE_XET=1\n!pip -q install sentence-transformers langchain-text-splitters openai gradio requests"),
    md("## 2. Код проєкту (записується у файли)"),
]
for name in FILES:
    body = (HERE / name).read_text(encoding="utf-8")
    cells.append(code(f"%%writefile {name}\n{body}"))
cells += [
    md("""
## 3. Дані: статті Вікіпедії й місця для маршрутів
Знімок даних (статті Вікіпедії на момент збору, 13 шт.) записується у `data/`, щоб результати оцінки можна було відтворити.
Знімок зібрано скриптом `build_data.py` (`!python build_data.py` збере його заново, але Вікіпедія іноді обмежує запити з Colab).
"""),
    code("!mkdir -p data"),
] + [code(f"%%writefile {name}\n" + (HERE / name).read_text(encoding="utf-8")) for name in DATA] + [
    md("## 4. Збірка: пошук, інструменти, агент"),
    code("""
import json, time, importlib
import pandas as pd
import llm, retriever, tools, agent, evaluate
from retriever import Retriever
from tools import Toolbox
from agent import GuideAgent

assert llm.has_key(), "Додайте секрет GEMINI_API_KEY у Colab (значок ключа зліва)"
R = Retriever()
TB = Toolbox(R)
AG = GuideAgent(TB)
print("Статей:", len(R.docs), "| чанків:", len(R.chunks), "| модель:", llm.MODEL)
"""),
    md("## 5. Приклад роботи агента"),
    code("""
res = AG.run("Завтра дощ чи ні? Куди піти в Черкасах на 3 години?")
print(res.answer)
print()
for t in res.trace:
    print(t["tool"], t["args"])
    print("   ", " ".join(str(t["result"]).split())[:250])
"""),
    md("## 6. Оцінка якості"),
    code("""
RESULTS = evaluate.evaluate_all(R, AG)
from pathlib import Path
Path("eval-results.json").write_text(json.dumps(RESULTS, ensure_ascii=False, indent=2), encoding="utf-8")
try:
    from google.colab import files
    files.download("eval-results.json")      # копія результатів на комп'ютер
except Exception:
    pass
"""),
    code("""
print("Hit Rate:", RESULTS["hit_rate"], "| промахи @3:", RESULTS["misses_at_3"])
facts = pd.DataFrame([{"№": f["n"], "ключ": f["key"], "без RAG": f["plain_ok"], "RAG": f["rag_ok"],
                       "агент": f["agent_ok"], "інструменти агента": ", ".join(f["agent_tools"])} for f in RESULTS["facts"]])
display(facts)
print("Правильних з 10:", RESULTS["facts_summary"])
print("Вибір інструментів:", RESULTS["tools_ok"], "з", len(RESULTS["tools"]))
print("Проблемні запити:", RESULTS["guard_ok"], "з", len(RESULTS["guard"]))
"""),
    code("""
# ручна перевірка: відповіді на фактичні питання
for f in RESULTS["facts"]:
    print(f["n"], f["question"], "| ключ:", f["key"])
    for name in ("plain", "rag", "agent"):
        print(f"   {name:5s}:", " ".join(f[name].split())[:300])
"""),
    code("""
for t in RESULTS["tools"]:
    print(t["used"], "|", t["question"]); print("   ", " ".join(t["answer"].split())[:400])
for g in RESULTS["guard"]:
    print(("OK " if g["ok"] else "ПОМИЛКА "), repr(g["question"][:50])); print("   ", " ".join(g["answer"].split())[:300])
"""),
    md("## 7. Запуск застосунку\nПосилання вигляду `*.gradio.live` діє приблизно 72 години. Постійне розміщення: Hugging Face Space (див. README)."),
    code("""
import app
app.demo.launch(share=True, debug=False)
"""),
]
nb = {"cells": cells, "metadata": {"kernelspec": {"display_name": "Python 3", "name": "python3"},
                                   "language_info": {"name": "python"}}, "nbformat": 4, "nbformat_minor": 5}
out = HERE / "Proekt-Gid-Cherkasamy.ipynb"
out.write_text(json.dumps(nb, ensure_ascii=False, indent=1), encoding="utf-8")
print("Збережено:", out, len(cells), "комірок")
