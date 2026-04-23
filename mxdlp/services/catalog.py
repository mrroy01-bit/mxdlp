import json
import re
from urllib.parse import urljoin, urlparse

import requests

from mxdlp.utils.headers import get_headers


class MXCatalogEngine:
    DEFAULT_SOURCE_URLS = (
        "https://www.mxplayer.in/web-series",
        "https://www.mxplayer.in/movies",
        "https://www.mxplayer.in/new-release",
        "https://www.mxplayer.in/list",
    )
    SITE_URL = "https://www.mxplayer.in"
    TITLE_PREFIXES = ("/movie/", "/show/")
    CATALOG_PREFIXES = ("/web-series", "/movies", "/new-release", "/list")

    def __init__(self, urls):
        self.urls = self.normalize_urls(urls)

    @classmethod
    def backend(cls):
        return cls(cls.DEFAULT_SOURCE_URLS)

    @classmethod
    def normalize_urls(cls, urls):
        if isinstance(urls, str):
            parts = urls.split(",")
        else:
            parts = list(urls)

        normalized = []
        seen = set()

        for part in parts:
            url = part.strip()
            if not url or url in seen:
                continue
            seen.add(url)
            normalized.append(url)

        return normalized

    @classmethod
    def looks_like_catalog_url(cls, url):
        path = urlparse(url).path.rstrip("/") or "/"
        return path in cls.CATALOG_PREFIXES or any(
            path.startswith(prefix + "/") for prefix in cls.CATALOG_PREFIXES
        )

    def fetch(self):
        results = []
        seen_urls = set()

        for source_url in self.urls:
            data = self.fetch_next_data(source_url)
            source_name = self.extract_source_name(data, source_url)

            for item in self.extract_results(data, source_name):
                if item["url"] in seen_urls:
                    continue
                seen_urls.add(item["url"])
                results.append(item)

        return results

    def fetch_next_data(self, url):
        try:
            response = requests.get(url, headers=get_headers(), timeout=30)
            response.raise_for_status()
        except requests.HTTPError as exc:
            status_code = exc.response.status_code if exc.response is not None else "unknown"
            raise RuntimeError(
                f"MX catalog page returned HTTP {status_code}: {url}"
            ) from exc
        except requests.RequestException as exc:
            raise RuntimeError(
                f"Unable to reach MX catalog page: {url}"
            ) from exc

        match = re.search(
            r'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>',
            response.text,
        )
        if not match:
            raise RuntimeError(f"NEXT_DATA not found on catalog page: {url}")

        return json.loads(match.group(1))

    def extract_source_name(self, data, fallback_url):
        page_props = data.get("props", {}).get("pageProps", {})
        seo_data = page_props.get("seoData", {})

        return (
            seo_data.get("title")
            or page_props.get("pageTitle")
            or page_props.get("title")
            or page_props.get("heading")
            or fallback_url
        )

    def extract_results(self, data, source_name):
        page_props = data.get("props", {}).get("pageProps", {})
        results = []
        seen_urls = set()

        def walk(node):
            if isinstance(node, dict):
                item = self.to_result(node, source_name)
                if item and item["url"] not in seen_urls:
                    seen_urls.add(item["url"])
                    results.append(item)

                for value in node.values():
                    walk(value)
                return

            if isinstance(node, list):
                for entry in node:
                    walk(entry)

        walk(page_props)
        return results

    def to_result(self, node, source_name):
        title = node.get("title") or node.get("name")
        path = node.get("webUrl") or node.get("shareUrl") or node.get("url")

        if not title or not path:
            return None

        url = urljoin(self.SITE_URL, path)
        if not self.is_title_url(url):
            return None

        release_date = node.get("releaseDate") or node.get("publishDate") or ""
        languages = (
            node.get("languages")
            or node.get("audioLanguages")
            or node.get("spokenLanguages")
            or []
        )
        item_type = (
            node.get("type")
            or node.get("contentType")
            or self.infer_type_from_url(url)
        )

        return {
            "title": title,
            "url": url,
            "type": self.format_type(item_type),
            "year": self.extract_year(release_date),
            "language": self.extract_language(languages),
            "description": node.get("description") or node.get("synopsis"),
            "source": source_name,
        }

    def is_title_url(self, url):
        parsed = urlparse(url)
        return parsed.netloc.endswith("mxplayer.in") and parsed.path.startswith(self.TITLE_PREFIXES)

    def infer_type_from_url(self, url):
        path = urlparse(url).path
        if path.startswith("/show/"):
            return "show"
        if path.startswith("/movie/"):
            return "movie"
        return None

    def format_type(self, item_type):
        if not item_type:
            return None
        return str(item_type).replace("tvshow", "show").replace("_", " ").title()

    def extract_year(self, value):
        if not value:
            return None
        text = str(value)
        match = re.search(r"(19|20)\d{2}", text)
        return match.group(0) if match else None

    def extract_language(self, languages):
        if isinstance(languages, list):
            return languages[0] if languages else None
        return str(languages) if languages else None
