import json
import re

import requests

from mxdlp.extractor.base import BaseExtractor
from mxdlp.utils.headers import get_headers


class MXPlayerExtractor(BaseExtractor):
    def get_page(self):
        res = requests.get(self.url, headers=get_headers())
        res.raise_for_status()
        return res.text

    def extract_next_data(self, html):
        match = re.search(
            r'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>',
            html,
        )
        if not match:
            raise Exception("NEXT_DATA not found")

        return json.loads(match.group(1))

    def extract_stream_data(self):
        html = self.get_page()
        data = self.extract_next_data(html)

        try:
            video = data["props"]["pageProps"]["video"]
            stream = video.get("stream", {})
            mpd_url = stream.get("dash") or stream.get("mpd")
            if not mpd_url:
                raise KeyError("dash")

            title = (
                video.get("title")
                or video.get("name")
                or data["props"]["pageProps"].get("seoData", {}).get("title")
                or "MX Player stream"
            )

            return {
                "title": title,
                "mpd_url": mpd_url,
            }
        except KeyError as exc:
            raise Exception("MPD not found") from exc

    def get_mpd(self):
        return self.extract_stream_data()["mpd_url"]
