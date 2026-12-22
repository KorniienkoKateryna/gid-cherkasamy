"""Виклик мовної моделі через OpenAI-сумісний API (за замовчуванням Gemini).

Ключ береться зі змінної середовища GEMINI_API_KEY (секрет Hugging Face Space)
або з секретів Google Colab. У коді ключів немає.
"""
import os
import re
import threading
import time

from openai import OpenAI

MODEL = os.environ.get("LLM_MODEL", "gemini-3.5-flash-lite")
BASE_URL = os.environ.get("LLM_BASE_URL", "https://generativelanguage.googleapis.com/v1beta/openai/")

# Безкоштовний тариф Gemini обмежує запити (gemini-3-flash-preview: 5 на хвилину і лише 20 на добу),
# тому взято gemini-3.5-flash-lite і між запитами робиться пауза. Із платним ключем: LLM_MIN_INTERVAL=0
MIN_INTERVAL = float(os.environ.get("LLM_MIN_INTERVAL", "4"))
_lock = threading.Lock()
_last_call = 0.0
_client = None


class LLMUnavailable(Exception):
    """Немає ключа або модель не відповідає."""


_key_cache = None


def get_api_key():
    """Ключ: змінна середовища або секрети Colab. Знайдений ключ запам'ятовується
    (userdata.get у Colab інколи тимчасово не відповідає, тому кілька спроб)."""
    global _key_cache
    if _key_cache:
        return _key_cache
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        try:                                  # Google Colab: Секрети (значок ключа зліва)
            from google.colab import userdata
        except ImportError:
            userdata = None
        for attempt in range(3 if userdata else 0):
            try:
                key = userdata.get("GEMINI_API_KEY")
                break
            except Exception:
                time.sleep(2)
    _key_cache = key or None
    return _key_cache


def has_key():
    return bool(get_api_key())


def _get_client():
    global _client
    if _client is None:
        key = get_api_key()
        if not key:
            raise LLMUnavailable("Не задано GEMINI_API_KEY")
        _client = OpenAI(api_key=key, base_url=BASE_URL, timeout=60, max_retries=0)
    return _client


def _wait_turn():
    """Чекає, щоб не перевищити ліміт запитів на хвилину."""
    global _last_call
    with _lock:
        wait = MIN_INTERVAL - (time.time() - _last_call)
        if wait > 0:
            time.sleep(wait)
        _last_call = time.time()


def chat(messages, temperature=0):
    """Повертає текст відповіді моделі. До 4 спроб; на помилку 429 чекає, скільки просить сервер."""
    last_error = None
    for attempt in range(4):
        _wait_turn()
        try:
            resp = _get_client().chat.completions.create(
                model=MODEL, temperature=temperature, messages=messages)
            return resp.choices[0].message.content or ""
        except LLMUnavailable:
            raise
        except Exception as e:                       # таймаут, 429, 503 ...
            last_error = e
            hint = re.search(r"retry in (\d+(?:\.\d+)?)s", str(e))
            time.sleep(min(float(hint.group(1)) + 2, 70) if hint else 8)
    raise LLMUnavailable(f"Модель не відповіла: {last_error}")
