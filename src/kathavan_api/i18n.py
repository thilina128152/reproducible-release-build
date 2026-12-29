"""Tiny translation helper for the web player shell."""
import json

from . import PACKAGE_DIR

LOCALE_DIR = PACKAGE_DIR / "locale"
_cache = {}


def strings(language):
    if language not in _cache:
        path = LOCALE_DIR / f"{language}.json"
        if not path.is_file():
            path = LOCALE_DIR / "en.json"
        with open(path, encoding="utf-8") as f:
            _cache[language] = json.load(f)
    return _cache[language]


def t(language, key):
    table = strings(language)
    return table.get(key) or strings("en").get(key, key)
