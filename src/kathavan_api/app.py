"""WSGI application for kathavan-api (standard library only)."""
import json
import mimetypes
from string import Template
from urllib.parse import parse_qs

from . import PACKAGE_DIR, version
from .catalogue import Catalogue
from .config import load_settings
from .i18n import t

TEMPLATE_DIR = PACKAGE_DIR / "templates"
STATIC_DIR = PACKAGE_DIR / "static"


def _render(name, **values):
    text = (TEMPLATE_DIR / name).read_text(encoding="utf-8")
    return Template(text).safe_substitute(**values).encode("utf-8")


def create_app(settings=None, catalogue=None):
    settings = settings or load_settings()
    catalogue = catalogue or Catalogue.load()

    def json_response(start_response, status, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        start_response(status, [("Content-Type", "application/json; charset=utf-8"),
                                ("Content-Length", str(len(body)))])
        return [body]

    def html_response(start_response, status, body):
        start_response(status, [("Content-Type", "text/html; charset=utf-8"),
                                ("Content-Length", str(len(body)))])
        return [body]

    def not_found(start_response, lang):
        body = _render("error.html", lang=lang, message=t(lang, "not_found"), code="404")
        return html_response(start_response, "404 Not Found", body)

    def app(environ, start_response):
        path = environ.get("PATH_INFO", "/") or "/"
        query = parse_qs(environ.get("QUERY_STRING", ""))
        lang = query.get("lang", [settings["default_language"]])[0]

        if path == "/healthz":
            return json_response(start_response, "200 OK",
                                 {"status": "ok", "version": version(), "debug": settings["debug"]})

        if path == "/v1/catalogue":
            try:
                number = int(query.get("page", ["1"])[0])
                size = int(query.get("size", [str(settings["page_size"])])[0])
                return json_response(start_response, "200 OK", catalogue.page(number, size))
            except ValueError as exc:
                return json_response(start_response, "400 Bad Request", {"error": str(exc)})

        if path == "/v1/search":
            q = query.get("q", [""])[0]
            language = query.get("language", [None])[0]
            return json_response(start_response, "200 OK",
                                 {"query": q, "results": catalogue.search(q, language)})

        if path.startswith("/v1/series/"):
            series = catalogue.get(path.rsplit("/", 1)[-1])
            if series is None:
                return json_response(start_response, "404 Not Found", {"error": "unknown series"})
            series = dict(series, stream_base=f"{settings['cdn_base']}/{series['id']}")
            return json_response(start_response, "200 OK", series)

        if path == "/":
            featured = catalogue.page(1, 6)["items"]
            cards = "\n".join(
                f'      <li class="card"><span class="lang">{s["language"]}</span> {s["title"]}</li>'
                for s in featured)
            body = _render("index.html", lang=lang, title=t(lang, "app_title"),
                           tagline=t(lang, "tagline"), cards=cards, version=version())
            return html_response(start_response, "200 OK", body)

        if path.startswith("/static/"):
            target = (STATIC_DIR / path[len("/static/"):]).resolve()
            if STATIC_DIR in target.parents and target.is_file():
                body = target.read_bytes()
                ctype = mimetypes.guess_type(target.name)[0] or "application/octet-stream"
                start_response("200 OK", [("Content-Type", ctype), ("Content-Length", str(len(body)))])
                return [body]

        return not_found(start_response, lang)

    return app
