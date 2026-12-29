import io
import json
import os
import sys
import unittest
from wsgiref.util import setup_testing_defaults

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from kathavan_api.app import create_app  # noqa: E402
from kathavan_api.catalogue import Catalogue  # noqa: E402

SETTINGS = {"debug": False, "page_size": 10, "cdn_base": "https://cdn.test/audio",
            "default_language": "en"}


def call(app, path, query=""):
    environ = {}
    setup_testing_defaults(environ)
    environ["PATH_INFO"] = path
    environ["QUERY_STRING"] = query
    captured = {}

    def start_response(status, headers):
        captured["status"] = status
        captured["headers"] = dict(headers)

    body = b"".join(app(environ, start_response))
    return captured["status"], captured["headers"], body


class AppTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app(settings=dict(SETTINGS))

    def test_health(self):
        status, _, body = call(self.app, "/healthz")
        self.assertEqual(status, "200 OK")
        data = json.loads(body)
        self.assertEqual(data["status"], "ok")
        self.assertRegex(data["version"], r"^\d+\.\d+\.\d+")

    def test_catalogue_paging(self):
        status, _, body = call(self.app, "/v1/catalogue", "page=2&size=5")
        self.assertEqual(status, "200 OK")
        data = json.loads(body)
        self.assertEqual(data["page"], 2)
        self.assertEqual(len(data["items"]), 5)

    def test_bad_page(self):
        status, _, _ = call(self.app, "/v1/catalogue", "page=0")
        self.assertEqual(status, "400 Bad Request")

    def test_search_by_language(self):
        status, _, body = call(self.app, "/v1/search", "q=&language=or")
        self.assertEqual(status, "200 OK")
        results = json.loads(body)["results"]
        self.assertTrue(results)
        self.assertTrue(all(r["language"] == "or" for r in results))

    def test_series_has_stream_base(self):
        first = Catalogue.load().series[0]
        status, _, body = call(self.app, "/v1/series/" + first["id"])
        self.assertEqual(status, "200 OK")
        self.assertTrue(json.loads(body)["stream_base"].startswith("https://cdn.test/audio/"))

    def test_home_page_renders(self):
        status, headers, body = call(self.app, "/")
        self.assertEqual(status, "200 OK")
        self.assertIn("text/html", headers["Content-Type"])
        self.assertIn(b"<ul class=\"cards\">", body)

    def test_static_icon(self):
        status, headers, body = call(self.app, "/static/icons/play.png")
        self.assertEqual(status, "200 OK")
        self.assertEqual(body[:8], b"\x89PNG\r\n\x1a\n")

    def test_static_cannot_escape(self):
        status, _, _ = call(self.app, "/static/../app.py")
        self.assertEqual(status, "404 Not Found")


if __name__ == "__main__":
    unittest.main()
