from urllib.parse import urljoin

import requests

from mxdlp.utils.headers import get_headers


class MXSearch:
    BASE_URL = "https://api.mxplayer.in/v1/web/search/resultv2"
    SITE_URL = "https://www.mxplayer.in"

    def __init__(self, query):
        self.query = query

    def fetch(self):
        params = {"query": self.query}
        headers = get_headers()
        headers["Content-Type"] = "application/json"

        try:
            res = requests.post(
                self.BASE_URL,
                params=params,
                json={},
                headers=headers,
                timeout=15,
            )
            res.raise_for_status()
            data = res.json()
            return self.parse(data)
        except requests.HTTPError as exc:
            status_code = exc.response.status_code if exc.response is not None else "unknown"
            raise RuntimeError(
                f"MX Player search API returned HTTP {status_code}."
            ) from exc
        except requests.RequestException as exc:
            raise RuntimeError(
                "Unable to reach the MX Player search API right now."
            ) from exc

    def parse(self, data):
        results = []
        seen_urls = set()

        for section in data.get("sections", []):
            for item in section.get("items") or []:
                title = item.get("title")
                path = item.get("webUrl") or item.get("shareUrl") or item.get("url")

                if not title or not path:
                    continue

                url = urljoin(self.SITE_URL, path)
                if url in seen_urls:
                    continue

                seen_urls.add(url)
                release_date = item.get("releaseDate", "")
                languages = item.get("languages") or []
                results.append({
                    "title": title,
                    "url": url,
                    "type": (item.get("type") or "").replace("tvshow", "show").title(),
                    "year": release_date[:4] if release_date else None,
                    "language": languages[0] if languages else None,
                    "description": item.get("description"),
                })

        return results
