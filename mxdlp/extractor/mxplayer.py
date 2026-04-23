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

    def get_mpd(self):
        html = self.get_page()
        data = self.extract_next_data(html)

        try:
            video = data["props"]["pageProps"]["video"]
            stream = video.get("stream", {})
            return stream.get("dash") or stream.get("mpd")
        except KeyError as exc:
            raise Exception("MPD not found") from exc
