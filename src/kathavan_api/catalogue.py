"""Read-only audio series catalogue, loaded from the seed file shipped with the package."""
import json

from . import PACKAGE_DIR

SEED_FILE = PACKAGE_DIR / "data" / "catalogue-seed.json"


class Catalogue:
    def __init__(self, series):
        self.series = sorted(series, key=lambda s: s["id"])
        self._by_id = {s["id"]: s for s in self.series}

    @classmethod
    def load(cls, path=SEED_FILE):
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        return cls(data["series"])

    def get(self, series_id):
        return self._by_id.get(series_id)

    def page(self, number, size):
        if number < 1 or size < 1:
            raise ValueError("page and size must be 1 or more")
        start = (number - 1) * size
        items = self.series[start:start + size]
        return {
            "page": number,
            "size": size,
            "total": len(self.series),
            "items": items,
        }

    def search(self, query, language=None, limit=20):
        query = (query or "").strip().lower()
        results = []
        for s in self.series:
            if language and s["language"] != language:
                continue
            haystack = " ".join([s["title"].lower()] + [t.lower() for t in s["tags"]])
            if query and query not in haystack:
                continue
            results.append(s)
            if len(results) >= limit:
                break
        return results
