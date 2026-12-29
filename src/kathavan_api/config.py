"""Settings for kathavan-api.

Values come from built-in defaults, then an optional developer overrides file,
then environment variables (highest priority).
"""
import json
import os

from . import PACKAGE_DIR

DEFAULTS = {
    "debug": False,
    "page_size": 20,
    "cdn_base": "https://cdn.kathavan.example/audio",
    "default_language": "hi",
}


def _find_local_overrides():
    # Developer convenience: config/local-overrides.json next to the package
    # (inside a release folder) or at the repository root. It is listed in
    # .gitignore and must never reach a server.
    for root in (PACKAGE_DIR.parent, PACKAGE_DIR.parent.parent):
        candidate = root / "config" / "local-overrides.json"
        if candidate.is_file():
            return candidate
    return None


def load_settings(environ=None):
    environ = os.environ if environ is None else environ
    settings = dict(DEFAULTS)
    override = _find_local_overrides()
    if override is not None:
        settings.update(json.loads(override.read_text(encoding="utf-8")))
    if "KATHAVAN_PAGE_SIZE" in environ:
        settings["page_size"] = int(environ["KATHAVAN_PAGE_SIZE"])
    if environ.get("KATHAVAN_DEBUG") == "1":
        settings["debug"] = True
    if "KATHAVAN_CDN_BASE" in environ:
        settings["cdn_base"] = environ["KATHAVAN_CDN_BASE"]
    return settings
