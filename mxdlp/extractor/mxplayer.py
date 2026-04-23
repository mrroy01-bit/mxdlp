import requests

from mxdlp.extractor.base import BaseExtractor
from mxdlp.utils.headers import get_headers
from mxdlp.utils.mxhtml import extract_best_title_from_html, extract_mpd_url_from_html, extract_next_data


class MXPlayerExtractor(BaseExtractor):
    def get_page(self):
        res = requests.get(self.url, headers=get_headers(), timeout=30)
        res.raise_for_status()
        return res.text

    def extract_next_data(self, html):
        data = extract_next_data(html)
        if data is None:
            raise Exception("NEXT_DATA not found")
        return data

    def extract_stream_data_from_next_data(self, data):
        video = data["props"]["pageProps"]["video"]
        stream = video.get("stream", {})
        third_party = stream.get("thirdParty", {}) if isinstance(stream, dict) else {}
        mpd_url = (
            stream.get("dash")
            or stream.get("mpd")
            or third_party.get("dashUrl")
        )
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

    def extract_stream_data_from_html(self, html):
        mpd_url = extract_mpd_url_from_html(html)
        if not mpd_url:
            raise Exception("MPD not found")

        return {
            "title": extract_best_title_from_html(html) or "MX Player stream",
            "mpd_url": mpd_url,
        }

    def extract_stream_data(self):
        html = self.get_page()

        try:
            data = self.extract_next_data(html)
            return self.extract_stream_data_from_next_data(data)
        except Exception:
            return self.extract_stream_data_from_html(html)

    def get_mpd(self):
        return self.extract_stream_data()["mpd_url"]
