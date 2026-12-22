import json
import os
from functools import lru_cache
from flask import session
from flask_login import current_user

TRANSLATIONS_DIR = os.path.join(os.path.dirname(__file__), "translations")
SUPPORTED_LANGUAGES = ("en", "kn")


@lru_cache(maxsize=4)
def _load_locale(lang: str) -> dict[str, str]:
    safe_lang = lang if lang in SUPPORTED_LANGUAGES else "en"
    path = os.path.join(TRANSLATIONS_DIR, f"{safe_lang}.json")
    if not os.path.exists(path):
        return {}
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def current_language() -> str:
    """Resolve active UI language from session, then logged-in user, defaulting to English."""
    lang = session.get("lang")
    if lang in SUPPORTED_LANGUAGES:
        return lang
    if current_user and getattr(current_user, "is_authenticated", False):
        user_lang = getattr(current_user, "language", "en")
        if user_lang in SUPPORTED_LANGUAGES:
            return user_lang
    return "en"


def t(key: str, default: str | None = None, **kwargs) -> str:
    """Translate a UI key into the current language, safely falling back to English."""
    lang = current_language()
    locale_data = _load_locale(lang)
    text = locale_data.get(key)
    if text is None and lang != "en":
        text = _load_locale("en").get(key)
    if text is None:
        text = default if default is not None else key
    if kwargs:
        try:
            return text.format(**kwargs)
        except (KeyError, ValueError):
            return text
    return text
