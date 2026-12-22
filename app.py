"""Gradio-застосунок «Гід Черкасами». Запуск: python app.py (потрібен GEMINI_API_KEY)."""
import time
from collections import deque

import gradio as gr

import llm
from agent import GuideAgent, check_question
from retriever import Retriever
from tools import Toolbox

TITLE = "Гід Черкасами"
DESCRIPTION = """
Асистент розповідає про **історію, пам'ятки й заклади культури Черкас**, показує **прогноз погоди**
і складає **маршрут на день** з часом та переходами. Факти беруться зі статей української Вікіпедії,
під відповіддю видно, **які інструменти й джерела** використано.

*Навчальний проєкт студентки ЧНУ, а не офіційний сервіс міста. Годин роботи, цін і афіші асистент не знає.*
"""
EXAMPLES = [
    "Коли і якого числа створили Черкаську обласну філармонію?",
    "Яка погода в Черкасах завтра?",
    "Склади маршрут на один день для тих, хто любить історію",
    "Завтра дощ. Куди піти в Черкасах на 3 години?",
    "Скільки коштує квиток до зоопарку?",
]
QUICK = {"Погода сьогодні": "Яка погода в Черкасах сьогодні?",
         "Маршрут на день": "Склади маршрут по Черкасах на один день",
         "Куди піти під дахом": "Куди піти в Черкасах під дахом? Склади план на 3 години"}

MAX_PER_HOUR = 60                  # проста загальна межа, щоб чужі запити не вичерпали ключ
_calls = deque()

print("Завантажую статті й модель пошуку (1-2 хвилини)...")
retriever = Retriever()
toolbox = Toolbox(retriever)
agent = GuideAgent(toolbox)
print(f"Готово: {len(retriever.chunks)} чанків.")


def rate_limited():
    now = time.time()
    while _calls and now - _calls[0] > 3600:
        _calls.popleft()
    if len(_calls) >= MAX_PER_HOUR:
        return True
    _calls.append(now)
    return False


def trace_markdown(result):
    if not result.trace and not result.sources:
        return "_Інструменти не викликалися._"
    parts = []
    if result.trace:
        parts.append("**Інструменти:**")
        for i, t in enumerate(result.trace, 1):
            short = " ".join(str(t["result"]).split())
            parts.append(f"{i}. `{t['tool']}` {t['args']}\n   - результат: {short[:300]}{'...' if len(short) > 300 else ''}")
    if result.sources:
        uniq = {}
        for s in result.sources:
            uniq[s["source"]] = max(uniq.get(s["source"], 0), s["score"])
        parts.append("**Джерела (статті Вікіпедії):** " + ", ".join(f"{n} ({sc})" for n, sc in uniq.items()))
    return "\n\n".join(parts)


def respond(message, history):
    history = history or []
    refusal = check_question(message)
    if refusal:                                              # порожній чи некоректний запит
        return "", history + [{"role": "user", "content": message or ""},
                              {"role": "assistant", "content": refusal}], "_Запит не оброблено._"
    if not llm.has_key():
        reply = "Не налаштовано ключ моделі (GEMINI_API_KEY). Адміністратор має додати його в секрети."
        return "", history + [{"role": "user", "content": message}, {"role": "assistant", "content": reply}], ""
    if rate_limited():
        reply = "Забагато запитів за годину. Спробуйте трохи пізніше."
        return "", history + [{"role": "user", "content": message}, {"role": "assistant", "content": reply}], ""
    result = agent.run(message, history)
    history = history + [{"role": "user", "content": message}, {"role": "assistant", "content": result.answer}]
    return "", history, trace_markdown(result)


def make_chatbot():
    try:
        return gr.Chatbot(type="messages", height=430, label="Розмова")
    except TypeError:                                        # нова версія Gradio: формат messages за замовчуванням
        return gr.Chatbot(height=430, label="Розмова")


with gr.Blocks(title=TITLE) as demo:
    gr.Markdown(f"# {TITLE}")
    gr.Markdown(DESCRIPTION)
    chatbot = make_chatbot()
    with gr.Row():
        box = gr.Textbox(placeholder="Запитайте про Черкаси...", show_label=False, scale=8)
        send = gr.Button("Надіслати", variant="primary", scale=1)
    with gr.Row():
        quick_buttons = [gr.Button(label, size="sm") for label in QUICK]
    gr.Examples(EXAMPLES, inputs=box, label="Приклади запитів")
    with gr.Accordion("Як працював агент: інструменти й джерела", open=True):
        trace = gr.Markdown("_Тут з'явиться послідовність викликів інструментів._")
    clear = gr.Button("Очистити розмову", size="sm")

    send.click(respond, [box, chatbot], [box, chatbot, trace])
    box.submit(respond, [box, chatbot], [box, chatbot, trace])
    for btn, text in zip(quick_buttons, QUICK.values()):
        btn.click(lambda h, t=text: respond(t, h), [chatbot], [box, chatbot, trace])
    clear.click(lambda: ([], "_Розмову очищено._"), None, [chatbot, trace])

if __name__ == "__main__":
    demo.launch()
